import unittest
import command_registry as registry

class RegistryTests(unittest.TestCase):
    def test_only_existing_read_only_handlers_are_registered(self):
        self.assertEqual([c.command_id for c in registry.COMMANDS], ["svc.status", "ledger.verify", "probe.loopback"])
        self.assertTrue(all(c.classification == "READ_ONLY" and c.enabled for c in registry.COMMANDS))

    def test_status_does_not_grant_authority_or_mutations(self):
        state = registry.status()
        self.assertFalse(state["authority_granted"])
        self.assertFalse(state["mutations_enabled"])
        self.assertEqual(state["commands"], 3)

    def test_empty_args_for_zero_arg_commands(self):
        self.assertTrue(registry.validate("svc.status", {})[0])
        self.assertTrue(registry.validate("ledger.verify", {})[0])

    def test_loopback_port_validation(self):
        self.assertTrue(registry.validate("probe.loopback", {"port": 1121})[0])
        for value in (None, True, 0, 65536, 1121.0, "1121"):
            self.assertFalse(registry.validate("probe.loopback", {"port": value})[0])
        self.assertFalse(registry.validate("probe.loopback", {})[0])

    def test_unknown_commands_and_arguments_are_rejected(self):
        self.assertFalse(registry.validate("ai.execute", {})[0])
        self.assertFalse(registry.validate("svc.status", {"shell": "id"})[0])

    def test_metadata_is_structured(self):
        rows = registry.describe()
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[2]["arguments"][0]["name"], "port")
        self.assertTrue(all(row["implementation"] for row in rows))

if __name__ == "__main__":
    unittest.main()
