import logging
import tkinter as tk
from pathlib import Path

from gui import SchedulerApp

if __name__ == "__main__":
    logging.basicConfig(filename=Path(__file__).with_name("job_execution.log"),
                        level=logging.INFO,
                        format="%(asctime)s - %(levelname)s - %(message)s")
    root = tk.Tk()
    SchedulerApp(root)
    root.mainloop()
