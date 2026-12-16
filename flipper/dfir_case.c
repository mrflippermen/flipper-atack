#include "dfir_case.h"
#include <string.h>

/* FDR1, ASCII and LF. Verified against the two XML fixtures by the host tests. */
static const char demo[] =
    "FDR1|06\n"
    "2026-11-10T14:30:00.000000000Z|01|06416|D|01|00002\n"
    "2026-11-10T14:30:02.000000000Z|02|04688|?|02|00001\n"
    "2026-11-10T14:30:05.123456700Z|01|04688|P|01|00003\n"
    "2026-11-10T14:30:10.000000100Z|01|04663|A|01|00004\n"
    "2026-11-10T14:30:10.000000200Z|01|05156|C|01|00001\n"
    "2026-11-10T14:35:00.000000000Z|01|01102|B|01|00005\n";

_Static_assert(sizeof(demo) - 1 <= DfirMaxBytes, "demo too large");

enum {
    Host = 31,
    EventId = 34,
    Kind = 40,
    Source = 42,
    Position = 45,
};

static unsigned decimal(const char* text, size_t width) {
    unsigned value = 0;
    for(size_t i = 0; i < width; ++i) {
        value = value * 10 + (unsigned)(text[i] - '0');
    }
    return value;
}

static bool digit(char c) {
    return c >= '0' && c <= '9';
}

static const char* label(char kind, unsigned id) {
    switch(kind) {
    case 'D': return id == 6416 ? "Dispositivo externo" : NULL;
    case 'P': return id == 4688 ? "Proceso creado" : NULL;
    case 'A': return id == 4663 ? "Acceso a objeto" : NULL;
    case 'C': return id == 5156 ? "Conexion permitida" : NULL;
    case 'B': return id == 1102 ? "Registro borrado" : NULL;
    case '?': return "Sin clasificar";
    default: return NULL;
    }
}

static bool row_valid(const char* row) {
    static const char shape[] = "####-##-##T##:##:##.#########Z|##|#####|@|##|#####\n";
    _Static_assert(sizeof(shape) - 1 == DfirRow, "invalid FDR1 layout");
    for(size_t i = 0; i < DfirRow; ++i) {
        if(shape[i] == '#') {
            if(!digit(row[i])) return false;
        } else if(shape[i] != '@' && shape[i] != row[i]) {
            return false;
        }
    }

    const unsigned year = decimal(row, 4);
    const unsigned month = decimal(row + 5, 2);
    const unsigned day = decimal(row + 8, 2);
    static const uint8_t days[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    if(!year || !month || month > 12 || !day) return false;
    const bool leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
    const unsigned max_day = (unsigned)days[month - 1] + (month == 2 && leap ? 1u : 0u);
    if(day > max_day || decimal(row + 11, 2) > 23 || decimal(row + 14, 2) > 59 ||
       decimal(row + 17, 2) > 59) {
        return false;
    }

    const unsigned id = decimal(row + EventId, 5);
    const unsigned source = decimal(row + Source, 2);
    const unsigned host = decimal(row + Host, 2);
    return id <= UINT16_MAX && label(row[Kind], id) && source && source <= 16 &&
           host && host <= DfirLimit && decimal(row + Position, 5) > 0;
}

bool dfir_validate(DfirCase* data, size_t size) {
    data->count = 0;
    data->current = 0;
    data->demo = false;
    data->details = false;
    const char* header = data->bytes;
    if(size < DfirHeader || size > DfirMaxBytes || memcmp(header, "FDR1|", 5) ||
       !digit(header[5]) || !digit(header[6]) || header[7] != '\n') {
        return false;
    }

    const size_t count = decimal(header + 5, 2);
    if(!count || count > DfirLimit || size != DfirHeader + count * DfirRow) return false;
    for(size_t i = 0; i < count; ++i) {
        const char* row = header + DfirHeader + i * DfirRow;
        if(!row_valid(row) || (i && memcmp(row - DfirRow, row, 30) > 0)) return false;
    }
    data->count = count;
    return true;
}

void dfir_demo(DfirCase* data) {
    memcpy(data->bytes, demo, sizeof(demo) - 1);
    data->demo = dfir_validate(data, sizeof(demo) - 1);
}

void dfir_step(DfirCase* data, DfirAction action) {
    if(!data->count) {
        if(action == DfirToggle) dfir_demo(data);
        return;
    }
    switch(action) {
    case DfirPrev:
        data->current = data->current ? data->current - 1 : data->count - 1;
        break;
    case DfirNext:
        data->current = (data->current + 1) % data->count;
        break;
    case DfirFirst:
        data->current = 0;
        break;
    case DfirLast:
        data->current = data->count - 1;
        break;
    case DfirToggle:
        data->details = !data->details;
        break;
    }
}

bool dfir_event(const DfirCase* data, DfirEvent* event) {
    if(data->current >= data->count || data->count > DfirLimit) return false;
    const char* row = data->bytes + DfirHeader + data->current * DfirRow;
    memcpy(event->utc, row, 30);
    event->utc[30] = '\0';
    event->host = decimal(row + Host, 2);
    event->event_id = decimal(row + EventId, 5);
    event->source = decimal(row + Source, 2);
    event->position = decimal(row + Position, 5);
    event->label = label(row[Kind], event->event_id);
    return event->label != NULL;
}
