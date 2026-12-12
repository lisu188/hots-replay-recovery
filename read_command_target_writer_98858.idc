#include <idc.idc>
static read_span(a, b) {
  auto size, base, ea;
  base = get_first_seg() - 0xBA000;
  while (a < b) {
    ea = base + a;
    size = create_insn(ea);
    if (size <= 0) { msg("GAP %X\n", a); a=a+1; }
    else { msg("OWNER %X %s\n", a, generate_disasm_line(ea, 0)); a=a+size; }
  }
}
static main() {
  inf_set_64bit(); if (!set_segm_addressing(get_first_seg(), 2)) qexit(10);
  read_span(0x63DC60, 0x63DDDB);
  read_span(0x6D1970, 0x6D1DD9);
  read_span(0x6D4250, 0x6D4406);
  read_span(0x6D4540, 0x6D46B8);
  read_span(0x6D46C0, 0x6D48AE);
  read_span(0x6D5520, 0x6D561B);
  read_span(0x202ADB0, 0x202AF63);
  qexit(0);
}
