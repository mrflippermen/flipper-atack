#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum {
    DfirLimit = 64,
    DfirHeader = 8,
    DfirRow = 51,
    DfirMaxBytes = DfirHeader + DfirLimit * DfirRow,
};

typedef enum {
    DfirPrev,
    DfirNext,
    DfirFirst,
    DfirLast,
    DfirToggle,
} DfirAction;

typedef struct {
    char bytes[DfirMaxBytes];
    size_t count;
    size_t current;
    bool demo;
    bool details;
} DfirCase;

typedef struct {
    char utc[31];
    const char* label;
    unsigned host;
    unsigned event_id;
    unsigned source;
    unsigned position;
} DfirEvent;

/* A zero count signals an invalid file. Nothing is displayed until the user selects the demo. */
bool dfir_validate(DfirCase* data, size_t size);
void dfir_demo(DfirCase* data);
void dfir_step(DfirCase* data, DfirAction action);
bool dfir_event(const DfirCase* data, DfirEvent* event);
