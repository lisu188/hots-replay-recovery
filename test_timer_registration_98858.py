"""Synthetic tests of registration order, declaration binding and direct mutation checks."""
import unittest

from timer_registration_98858 import hooks,rebindings,resolve


class TimerRegistrationTests(unittest.TestCase):
    def test_constants_and_declared_fields(self):
        decls = {("","queue"):("Queue",["2"]),("Queue","alarm"):("timer",["4"])}
        constants = {"Team":"1","Kind":"3"}
        self.assertEqual(resolve("queue[Team].alarm[(Kind)]",decls,constants),"queue[1].alarm[3]")
        for ref in ("queue[2].alarm[3]","queue[1].alarm[4]","queue[i].alarm[3]",
                    "queue[1].alarm[1+2]","queue[1]","queue[1].alarm"):
            with self.assertRaises(ValueError):
                resolve(ref,decls,constants)

    def test_own_trigger_and_call_order(self):
        body = '''t = TriggerCreate("action");
TriggerAddEventTimer(t, x);
TriggerEnable(t, false);
TriggerAddEventTimer(t, x);'''
        self.assertEqual(list(hooks([("t","action",body)])),
                         [(0,"t","action","x",None),(0,"t","action","x",False)])
        for old,new in (("Timer(t","Timer(b"),("Enable(t","Enable(b"),("Enable(t, false)","Enable(t, flag)"),
                        ('"action"','"other"'),("TriggerEnable(t, false)","x = TimerCreate()")):
            with self.assertRaises(ValueError):
                list(hooks([("t","action",body.replace(old,new))]))

    def test_ancestor_and_sibling_writes(self):
        src = '''q[i].sibling = value;
q[i].alarm = next;
q[idx[j]] = other;
if (q[i].alarm == other) {
    Print("q[0].alarm = comment");
}
// q[i] = ignored;
'''
        self.assertEqual(rebindings(src,{},["q[0].alarm","q[1].alarm"]),{("q","alarm"):2})

    def test_dynamic_index_and_missing_close(self):
        with self.assertRaises(ValueError):
            rebindings("q[idx[j].alarm = next;",{},["q[0].alarm"])


if __name__=="__main__":
    unittest.main()
