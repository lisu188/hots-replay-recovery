#include <idc.idc>

static main()
{
  auto base, root, table, i;
  base = get_imagebase();
  if (!inf_is_64bit() || base != 0x140000000) qexit(10);
  root = base + 0x2F73050;
  table = get_qword(root);
  if (table != base + 0x26EC238) qexit(11);
  msg("REPLAY_LISTENER_ROOT %X %X\n", root-base, table-base);
  for (i = 0; i < 4; i++)
    msg("REPLAY_LISTENER_CELL %d %X\n", i, get_qword(table+8*i)-base);
  qexit(0);
}
