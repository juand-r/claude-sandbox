/* Memory map of the Glass computer, docs/ARCHITECTURE.md, section 2. */
ENTRY(_start)
MEMORY
{
  program (rx) : ORIGIN = 0x00000, LENGTH = 16K
  tables  (r)  : ORIGIN = 0x10000, LENGTH = 2K
  ram     (rw) : ORIGIN = 0x20000, LENGTH = 6K
}
SECTIONS
{
  .text : { *(.text.init) *(.text) } > program
  .data : { data_start = .; *(.data) . = ALIGN(4); data_end = .; } > ram AT > tables
  data_in_tables = LOADADDR(.data);
}
