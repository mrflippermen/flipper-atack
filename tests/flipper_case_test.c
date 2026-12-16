#include "dfir_case.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

static void navigation(void) {
    DfirCase data = {0};
    DfirEvent event;
    assert(!dfir_event(&data, &event));
    dfir_step(&data, DfirNext);
    assert(data.count == 0);
    dfir_step(&data, DfirToggle);
    assert(data.demo && data.count == 6 && data.current == 0);
    assert(dfir_event(&data, &event));
    assert(event.event_id == 6416 && event.host == 1 && event.position == 2);
    assert(strcmp(event.utc, "2026-11-10T14:30:00.000000000Z") == 0);
    dfir_step(&data, DfirPrev);
    assert(data.current == 5);
    dfir_step(&data, DfirNext);
    assert(data.current == 0);
    dfir_step(&data, DfirNext);
    assert(dfir_event(&data, &event));
    assert(event.host == 2 && event.source == 2 && event.event_id == 4688);
    assert(strcmp(event.label, "Sin clasificar") == 0);
    dfir_step(&data, DfirToggle);
    assert(data.details);
    dfir_step(&data, DfirLast);
    assert(data.current == 5 && data.details);
    dfir_step(&data, DfirFirst);
    dfir_step(&data, DfirToggle);
    assert(data.current == 0 && !data.details);
}

static void check_export(const char* path) {
    DfirCase data = {0};
    DfirCase example;
    dfir_demo(&example);
    FILE* file = fopen(path, "rb");
    assert(file);
    size_t n = fread(data.bytes, 1, sizeof(data.bytes), file);
    assert(feof(file));
    fclose(file);
    assert(dfir_validate(&data, n) && !data.demo);
    assert(data.count == example.count && memcmp(data.bytes, example.bytes, n) == 0);
    for(size_t i = 0; i < n; ++i) {
        assert(!dfir_validate(&data, i));
        assert(!data.count);
        data.bytes[i] = 0;
        assert(!dfir_validate(&data, n));
        data.bytes[i] = example.bytes[i];
    }
    assert(!dfir_validate(&data, n + 1));
    assert(!dfir_validate(&data, DfirMaxBytes + 1));
    /* A well-formed row must still have a valid date, label and time order. */
    char* first = data.bytes + DfirHeader;
    memcpy(first + 5, "02-30", 5);
    assert(!dfir_validate(&data, n));
    memcpy(first + 5, "11-10", 5);
    first[40] = 'C';
    assert(!dfir_validate(&data, n));
    first[40] = 'D';
    first[18] = '3';
    assert(!dfir_validate(&data, n));
    first[18] = '0';
    assert(dfir_validate(&data, n));
}

static void limits(void) {
    DfirCase data = {0};
    dfir_demo(&data);
    memcpy(data.bytes, "FDR1|01\n", DfirHeader);
    assert(dfir_validate(&data, DfirHeader + DfirRow));
    dfir_step(&data, DfirPrev);
    dfir_step(&data, DfirNext);
    assert(data.current == 0);
    memcpy(data.bytes, "FDR1|64\n", DfirHeader);
    for(size_t i = 1; i < DfirLimit; ++i) {
        memcpy(data.bytes + DfirHeader + DfirRow * i, data.bytes + DfirHeader, DfirRow);
    }
    assert(dfir_validate(&data, DfirMaxBytes));
    assert(data.count == DfirLimit);
    dfir_step(&data, DfirLast);
    assert(data.current == 63);
    DfirEvent last;
    assert(dfir_event(&data, &last) && last.event_id == 6416);
    memcpy(data.bytes, "FDR1|65\n", DfirHeader);
    assert(!dfir_validate(&data, DfirMaxBytes));
}

int main(int argc, char** argv) {
    assert(argc == 2);
    navigation();
    check_export(argv[1]);
    limits();
    puts("Flipper DFIR: OK");
    return 0;
}
