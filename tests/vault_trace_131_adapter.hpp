#pragma once
// TTWVR 1.3.1 x86, SHA256 08D04824C55BE265F0CC062180D0E3121E2D312826588B35711B3C58DEFF7908
// Diagnostic data only. No call or patch. The status caller pushes
// the '[mp] command' format at +2189C4 and pops its own 7 arguments
// (cdecl). Its logger at +6A090 reserves a slot with lock xadd,
// masks the old sequence by 0x7FF, strides 0xF8 and formats at +0x10.
// Read only new [mp] events from a verified private game.
#define FC_TRACE_SEQUENCE 0x1706F50
#define FC_TRACE_SLOTS 0x168AF50
#define FC_TRACE_COUNT 2048
#define FC_TRACE_STRIDE 248
#define FC_TRACE_TEXT 16
