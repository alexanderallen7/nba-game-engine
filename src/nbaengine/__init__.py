"""NBA forecasts from player ratings."""
import os

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):     # stay polite on a shared laptop
    os.environ.setdefault(_name, "4")
