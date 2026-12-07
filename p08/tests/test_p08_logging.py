# WSU-DTS 206 MeterFlow | Practical 8 tests: the log
import logging
import os
import re
import unittest

from meterflow.logs import log, new_run_id, setup_logging, stage
from tests.helpers import TempDirMixin


class LoggingTest(TempDirMixin, unittest.TestCase):
    def tearDown(self):
        for h in list(log.handlers):
            log.removeHandler(h)
            h.close()
        super().tearDown()

    def read(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_run_id(self):
        self.assertRegex(new_run_id(), r"^\d{8}T\d{6}-[0-9a-f]{4}$")
        self.assertNotEqual(new_run_id(), new_run_id())

    def test_file_has_time_level_and_run_id(self):
        path = os.path.join(self.tmp, "logs", "m.log")
        setup_logging(path, "RUN-1", console_level=logging.CRITICAL)
        log.info("hello %d", 42)
        line = self.read(path).strip()
        self.assertRegex(line, r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d INFO    run=RUN-1 hello 42$")

    def test_debug_goes_to_the_file_only(self):
        path = os.path.join(self.tmp, "m.log")
        setup_logging(path, "R", console_level=logging.INFO)
        console = [h for h in log.handlers if not isinstance(h, logging.FileHandler)]
        self.assertEqual([h.level for h in console], [logging.INFO])
        log.debug("detail")
        self.assertIn("DEBUG", self.read(path))

    def test_the_file_is_appended_and_handlers_not_doubled(self):
        path = os.path.join(self.tmp, "m.log")
        setup_logging(path, "A", console_level=logging.CRITICAL)
        log.info("one")
        setup_logging(path, "B", console_level=logging.CRITICAL)
        log.info("two")
        lines = self.read(path).splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("run=A one", lines[0])
        self.assertIn("run=B two", lines[1])
        self.assertEqual(len(log.handlers), 2)

    def test_stage_reports_success_and_failure(self):
        with self.assertLogs("meterflow", level="DEBUG") as cm:
            with stage("clean"):
                pass
            with self.assertRaises(ZeroDivisionError):
                with stage("load"):
                    1 / 0
        text = "\n".join(cm.output)
        self.assertIn("stage clean: started", text)
        self.assertRegex(text, r"INFO:meterflow:stage clean: finished in \d+\.\d\d s")
        self.assertRegex(text, r"ERROR:meterflow:stage load: FAILED after \d+\.\d\d s: ZeroDivisionError")


if __name__ == "__main__":
    unittest.main()
