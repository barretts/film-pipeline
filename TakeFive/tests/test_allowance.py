"""A retry or interrupted local job must leave a recoverable receipt."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from takefive import allowance
from takefive.casting import read_json


class Limits(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.value = allowance.Allowance(self.root,60,1)
        self.value.load()
        token = allowance.ACTIVE.set(self.value)
        self.addCleanup(allowance.ACTIVE.reset,token)

    def test_refuse_before_inference_and_resume(self):
        with self.assertRaisesRegex(ValueError,"gpu-minutes"),allowance.job("motion","s1",85):
            self.fail("This should never be submitted")
        with patch.object(allowance.time,"monotonic",side_effect=[1,37]):
            with allowance.job("motion","s1",45):
                pending = allowance.Allowance(self.root,60,1)
                pending.load()
                self.assertEqual(pending.elapsed(),45)
        self.assertEqual(self.value.elapsed(),36)
        with self.assertRaisesRegex(ValueError,"24 s"),pending.run("motion","s2",25):
            self.fail("The first job must count")
        resumed = allowance.Allowance(self.root,140,1)
        with resumed.run("motion","s2",25):
            pass
        self.assertEqual(len(resumed.rows),2)
        self.assertEqual({v["status"] for v in resumed.rows.values()},{"finished"})

    def test_interrupted_job_is_charged_once(self):
        with patch.object(allowance.time,"monotonic",side_effect=[2,63,64]):
            with self.assertRaisesRegex(ValueError,"allowance spent"),allowance.job("photo","a",4):
                allowance.checkpoint()
        with self.assertRaisesRegex(ValueError,"gpu-minutes"),allowance.job("motion","b",10):
            self.fail()
        row = read_json(self.value.path)
        self.assertEqual(row["seconds"],62.)
        self.assertEqual(next(iter(row["jobs"].values()))["status"],"stopped")

    def test_correction_limit_survives_reopen(self):
        allowance.retry("casting","a")
        allowance.retry("casting","a")
        with self.assertRaisesRegex(ValueError,"max-corrections"):
            allowance.retry("camera","b")
        self.assertEqual(read_json(self.value.path)["corrections"],["casting/a"])
        for n in [-1,0,float("nan"),float("inf")]:
            with self.assertRaises(ValueError):
                allowance.Allowance(self.root,n,1)
