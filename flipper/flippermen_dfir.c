#include <furi.h>
#include <gui/gui.h>
#include <gui/view.h>
#include <gui/view_dispatcher.h>
#include <storage/storage.h>
#include <stdio.h>

#include "dfir_case.h"

enum { TimelineView = 0 };

static void load_case(DfirCase* data) {
    Storage* storage = furi_record_open(RECORD_STORAGE);
    File* file = storage_file_alloc(storage);
    data->count = 0;
    if(storage_file_open(file, APP_DATA_PATH("caso.fdr"), FSAM_READ, FSOM_OPEN_EXISTING)) {
        const uint64_t size = storage_file_size(file);
        if(size >= DfirHeader && size <= DfirMaxBytes &&
           storage_file_read(file, data->bytes, (size_t)size) == size) {
            dfir_validate(data, (size_t)size);
        }
    } else if(storage_file_get_error(file) == FSE_NOT_EXIST) {
        dfir_demo(data);
    }
    storage_file_close(file);
    storage_file_free(file);
    furi_record_close(RECORD_STORAGE);
}

static void center(Canvas* canvas, int32_t y, const char* text) {
    canvas_draw_str_aligned(canvas, 64, y, AlignCenter, AlignBottom, text);
}

static void right(Canvas* canvas, int32_t y, const char* text) {
    canvas_draw_str_aligned(canvas, 125, y, AlignRight, AlignBottom, text);
}

static void draw(Canvas* canvas, void* model) {
    const DfirCase* data = model;
    DfirEvent event;
    char line[40];
    canvas_clear(canvas);
    canvas_set_color(canvas, ColorBlack);
    if(!dfir_event(data, &event)) {
        canvas_set_font(canvas, FontPrimary);
        center(canvas, 14, "Error de lectura");
        canvas_set_font(canvas, FontSecondary);
        center(canvas, 29, "Revisa caso.fdr");
        center(canvas, 41, "Formato FDR1, 1-64 filas");
        center(canvas, 59, "OK: demo   Atras: salir");
        return;
    }

    canvas_draw_box(canvas, 0, 0, 128, 12);
    canvas_set_color(canvas, ColorWhite);
    canvas_set_font(canvas, FontSecondary);
    canvas_draw_str(canvas, 3, 9, data->demo ? "DFIR  /  DEMO" : "DFIR  /  MICROSD");
    snprintf(line, sizeof(line), "%u/%u", (unsigned)data->current + 1, (unsigned)data->count);
    right(canvas, 9, line);
    canvas_set_color(canvas, ColorBlack);

    if(data->details) {
        snprintf(line, sizeof(line), "%.10s   UTC", event.utc);
        center(canvas, 23, line);
        center(canvas, 35, event.utc + 11);
        snprintf(line, sizeof(line), "Fuente %u   Fila %u", event.source, event.position);
        center(canvas, 47, line);
    } else {
        canvas_set_font(canvas, FontPrimary);
        snprintf(line, sizeof(line), "%.8s UTC", event.utc + 11);
        canvas_draw_str(canvas, 3, 25, line);
        snprintf(line, sizeof(line), "PC-%02u", event.host);
        right(canvas, 25, line);
        canvas_set_font(canvas, FontSecondary);
        snprintf(line, sizeof(line), "ID %u", event.event_id);
        center(canvas, 36, line);
        center(canvas, 47, event.label);
    }

    canvas_draw_frame(canvas, 2, 50, 124, 3);
    canvas_draw_box(canvas, 3, 51, (data->current + 1) * 122 / data->count, 1);
    center(canvas, 63, data->details ? "<     OK: resumen     >" : "<     OK: detalle     >");
}

static bool input(InputEvent* event, void* context) {
    if(event->type != InputTypeShort && event->type != InputTypeRepeat) return false;
    DfirAction action;
    switch(event->key) {
    case InputKeyLeft: action = DfirPrev; break;
    case InputKeyRight: action = DfirNext; break;
    case InputKeyUp: action = DfirFirst; break;
    case InputKeyDown: action = DfirLast; break;
    case InputKeyOk:
        if(event->type != InputTypeShort) return false;
        action = DfirToggle;
        break;
    default: return false;
    }
    View* view = context;
    with_view_model(view, DfirCase * data, { dfir_step(data, action); }, true);
    return true;
}

static uint32_t previous(void* context) {
    UNUSED(context);
    return VIEW_NONE;
}

int32_t flippermen_dfir_app(void* context) {
    UNUSED(context);
    Gui* gui = furi_record_open(RECORD_GUI);
    ViewDispatcher* dispatcher = view_dispatcher_alloc();
    View* view = view_alloc();
    view_allocate_model(view, ViewModelTypeLocking, sizeof(DfirCase));
    with_view_model(view, DfirCase * data, { load_case(data); }, false);
    view_set_context(view, view);
    view_set_draw_callback(view, draw);
    view_set_input_callback(view, input);
    view_set_previous_callback(view, previous);
    view_dispatcher_add_view(dispatcher, TimelineView, view);
    view_dispatcher_attach_to_gui(dispatcher, gui, ViewDispatcherTypeFullscreen);
    view_dispatcher_switch_to_view(dispatcher, TimelineView);
    view_dispatcher_run(dispatcher);
    view_dispatcher_remove_view(dispatcher, TimelineView);
    view_free(view);
    view_dispatcher_free(dispatcher);
    furi_record_close(RECORD_GUI);
    return 0;
}
