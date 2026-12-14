"""Periodic lease expiration. No held-input feature in this pilot."""
import logging
import threading

class LeaseWatchdog:
    def __init__(self, control, interval=1.0):
        self.control = control
        self.interval = interval
        self.stop_event = threading.Event()
        self.thread = None

    def sweep(self):
        with self.control.identity.transaction() as db:
            self.control._current(db, int(self.control.identity.clock()))

    def _loop(self):
        while not self.stop_event.wait(self.interval):
            try:
                self.sweep()
            except Exception:
                # No credentials or input arguments in logs.
                logging.getLogger(__name__).error('Lease watchdog sweep failed')

    def start(self):
        if self.thread is not None: raise RuntimeError('Watchdog already started')
        self.thread = threading.Thread(target=self._loop, name='adega-lease-watchdog',daemon=True)
        self.thread.start()
        return self

    def close(self):
        self.stop_event.set()
        if self.thread is not None: self.thread.join(timeout=7)
