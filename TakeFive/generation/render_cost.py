"""Measure each local render stage, including stages stopped for review."""
from contextlib import contextmanager
import ctypes as c
from datetime import datetime, timezone
import json
import os
import threading
import time


class Memory(c.Structure):
    _fields_ = [("total",c.c_ulonglong),("free",c.c_ulonglong),("used",c.c_ulonglong)]


class Meter:
    def __init__(self):
        self.nvml = None
        self.peak = None
        self.device = c.c_void_p()
        self.stop = threading.Event()
        self.thread = None
        try:
            lib = c.WinDLL("nvml.dll") if os.name=="nt" else c.CDLL("libnvidia-ml.so.1")
            if lib.nvmlInit_v2()==0:
                self.nvml = lib
                if lib.nvmlDeviceGetHandleByIndex_v2(0,c.byref(self.device))==0:
                    self.thread = threading.Thread(target=self.sample,daemon=True)
                    self.thread.start()
        except (AttributeError,OSError):
            self.close()

    def sample(self):
        memory = Memory()
        try:
            while True:
                if self.nvml.nvmlDeviceGetMemoryInfo(self.device,c.byref(memory))==0:
                    self.peak = max(self.peak or 0,round(memory.used/2**20))
                if self.stop.wait(.5):
                    break
        except (AttributeError,OSError):
            pass

    def energy(self):
        value = c.c_ulonglong()
        try:
            if self.device.value and self.nvml.nvmlDeviceGetTotalEnergyConsumption(self.device,c.byref(value))==0:
                return value.value
        except (AttributeError,OSError):
            pass
        return None

    def close(self):
        if self.thread is not None:
            self.stop.set()
            self.thread.join()
        if self.nvml is not None:
            self.nvml.nvmlShutdown()
            self.nvml = None


@contextmanager
def measure(project, stage):
    """Board-wide counters on the first GPU. No assumption about local power prices."""
    meter = Meter()
    start = time.monotonic()
    initial = meter.energy()
    result = {"stage":stage,"utc":datetime.now(timezone.utc).isoformat(),"finished":False}
    try:
        yield result
        result["finished"] = True
    finally:
        final = meter.energy()
        meter.close()
        result.update(seconds=round(time.monotonic()-start,2),peak_mib=meter.peak,board_wh=None)
        if initial is not None and final is not None and final>=initial:
            result["board_wh"] = round((final-initial)/3600000,4)
        with (project/"costs.jsonl").open("a",encoding="utf-8") as out:
            out.write(json.dumps(result)+"\n")
