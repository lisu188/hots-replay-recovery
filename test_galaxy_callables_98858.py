"""Synthetic tests for the pinned Galaxy source patterns."""
import unittest

from galaxy_callables_98858 import bind,scan


class GalaxyCallables(unittest.TestCase):
    def test_insert_at_first_include_instead_of_file_sort(self):
        src = '''void start () {}
include "TriggerLibs/B"
include "TriggerLibs/a"
void end () {}'''
        files = {"b.galaxy":'void before () {}\ninclude "TriggerLibs/A"\nvoid after () {}',
                 "a.galaxy":'native bool external (int x);\ninclude "TriggerLibs/b"'}
        entries,includes,_,_ = scan(src,files)
        self.assertEqual([d.name for d in entries],["start","before","external","after","end"])
        self.assertEqual(entries[2].kind,"native")
        self.assertEqual([f for *_,f in includes],[True,True,False,False])

    def test_strings_comments_and_inline_body(self):
        src = '''/* void ignored () {
} */
bool OneIn (int x) { return Rand(1, x) == 1; }
void use () {
    // TriggerCreate("bad");
    Print("ignore() } // {");
}'''
        entries,_,created,calls = scan(src,{})
        self.assertEqual([d.line for d in entries],[3,4])
        self.assertEqual(dict(calls),{"Print":1,"Rand":1})
        self.assertFalse(created)

    def test_exact_callback_name_and_return(self):
        src = '''bool replacement (bool testConds, bool runActions);
void install () {
    t = TriggerCreate("replacement");
}
bool replacement (bool testConds, bool runActions) { return true; }'''
        entries,_,created,_ = scan(src,{})
        direct = [("t","replacement",'t = TriggerCreate("replacement");')]
        _,names,defs = bind(entries,created,direct)
        self.assertEqual(names,("replacement",))
        self.assertEqual((defs[0].name,defs[0].result,defs[0].role),("replacement","bool","direct_callback"))
        for bad in (src.replace("bool replacement","int replacement"),
                    src+"\n"+src.splitlines()[-1],src.rpartition("\n")[0],
                    src.replace("bool replacement (bool testConds","bool replacement (int testConds",1)):
            rows,_,refs,_ = scan(bad,{})
            with self.assertRaises(ValueError):
                bind(rows,refs,direct)

    def test_unresolved_includes_indirect_callback_and_duplicate_literal(self):
        for bad in ('include "TriggerLibs/unknown"','void f () {\n t = TriggerCreate(name);\n}',
                    'void f () {','void f (\nint k) {}'):
            with self.assertRaises(ValueError):
                scan(bad,{})
        src = '''void reg () {
    a = TriggerCreate("fn");
    b = TriggerCreate("fn");
}
bool fn (bool testConds, bool runActions) { return true; }'''
        rows,_,refs,_ = scan(src,{})
        with self.assertRaises(ValueError):
            bind(rows,refs,[])


if __name__=="__main__":
    unittest.main()
