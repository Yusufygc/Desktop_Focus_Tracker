"""
SingleInstanceGuard birim testleri.
"""

import unittest
import uuid

from PySide6.QtCore import QCoreApplication

from app.core.single_instance import SingleInstanceGuard


class TestSingleInstanceGuard(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._app = QCoreApplication.instance() or QCoreApplication([])

    def test_second_instance_notifies_first_and_returns_false(self):
        server_name = f"FocusTracker_Test_{uuid.uuid4().hex}"
        first = SingleInstanceGuard(server_name=server_name)
        second = SingleInstanceGuard(server_name=server_name)

        activated = []
        first.activateRequested.connect(lambda: activated.append(True))

        try:
            self.assertTrue(first.try_acquire())
            self.assertFalse(second.try_acquire())

            for _ in range(20):
                self._app.processEvents()
                if activated:
                    break

            self.assertEqual(len(activated), 1)
        finally:
            second.release()
            first.release()

        third = SingleInstanceGuard(server_name=server_name)
        try:
            self.assertTrue(third.try_acquire())
        finally:
            third.release()


if __name__ == "__main__":
    unittest.main()
