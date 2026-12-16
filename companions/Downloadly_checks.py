import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

from downloadly.control import Mailbox
from downloadly.downloader import DONE, DOWNLOADING, Downloader, Job
from tests.test_downloader import FakeYDL


class TestDownloads(unittest.TestCase):
    def test_control(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            box = Mailbox("downloadly", folder)
            FakeYDL.script = "ok"
            ready = threading.Event()
            finished = threading.Event()

            def notify(_, data):
                if data.get("state") == DOWNLOADING:
                    ready.set()
                if data.get("state") == DONE:
                    finished.set()

            worker = Downloader(
                notify,
                ydl_class=FakeYDL,
                tool_options={},
            )
            job = Job(url="https://example.org", fmt="mp4", quality="720", folder=folder)
            job.paused.set()
            try:
                worker.add(job)
                self.assertTrue(ready.wait(3))
                self.assertEqual(worker.status()["state"], "paused")
                (folder / "downloadly.request").write_text(
                    json.dumps(dict(time=time.time(), op="resume"))
                )
                box.poll(worker.control, worker.status)
                self.assertFalse(job.paused.is_set())
                self.assertTrue(finished.wait(3))
                self.assertEqual(job.state, DONE)
            finally:
                worker.stop()
                worker.join(3)
