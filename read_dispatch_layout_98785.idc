#include <idc.idc>

static span(base, record)
{
  msg("SYNC_LAYOUT_SPAN %X %X %X %X\n", record, get_wide_dword(base + record),
      get_wide_dword(base + record + 4), get_wide_dword(base + record + 8));
}

static main()
{
  auto base, i, table;
  base = get_imagebase();
  if (!inf_is_64bit() || base != 0x140000000) qexit(10);
  table = base + 0x27BC628;
  for (i = 0; i < 7; i++)
    msg("SYNC_LAYOUT_CONTEXT %d %X\n", i, get_qword(table + 8 * i) - base);
  msg("SYNC_LAYOUT_GETTER %X\n", get_qword(table + 0x110) - base);
  for (i = 0; i < 1024; i++)
    msg("SYNC_LAYOUT_CRC %d %08X\n", i, get_wide_dword(base + 0x2648210 + 4 * i));
  span(base, 0x430534C);
  span(base, 0x439DDE8);
  span(base, 0x439DEFC);
  span(base, 0x439DF5C);
  qexit(0);
}
