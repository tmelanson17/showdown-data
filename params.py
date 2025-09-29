# if DEBUG, then only requests data from 1 battle
DEBUG = False

# set battle formats whose data you want
FORMATS = [
    "gen3ou",
]

# set directory where data should be stored (relative path)
# directory will be created if it doesn't exist
SAVE_DIR = "battles"

# max number of battles to save per file: (use this to balance I/O throughput vs RAM usage)
BATCH_SIZE = 100

LOG_FILENAME = "showdown.log"
