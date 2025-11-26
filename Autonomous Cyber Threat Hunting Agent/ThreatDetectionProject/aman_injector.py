import pandas as pd
import json
import time
import os
import random
from datetime import datetime

TEST_SET_PATH = 'UNSW_NB15_testing-set.csv'
INJECTION_FILE_PATH = 'threat_to_inject.json'
SLEEP_SECONDS = 2


def inject_record(df, record_type='attack'):
    """
    Selects a random record of the given type from `df` and writes it to the JSON file.
    Overwrites the JSON file each time.

    :param df: pandas.DataFrame already loaded from TEST_SET_PATH
    :param record_type: 'attack' or 'normal'
    :returns: (success: bool, message: str)
    """
    try:
        if record_type == 'attack':
            # Find a 'DoS' attack record
            attack_records = df[df['attack_cat'] == 'DoS']
            if attack_records.empty:
                return False, "No 'DoS' attack records found in the dataset."
            record = attack_records.sample(1).iloc[0]
        else:  # 'normal'
            normal_records = df[df['label'] == 0]
            if normal_records.empty:
                return False, "No 'Normal' records (label==0) found in the dataset."
            record = normal_records.sample(1).iloc[0]

        # Convert the record to a dictionary and write (overwrite) the JSON file
        data_to_inject = record.to_dict()
        with open(INJECTION_FILE_PATH, 'w') as f:
            json.dump(data_to_inject, f)

        return True, f"Injected a random '{record_type}' record into '{INJECTION_FILE_PATH}'."

    except Exception as e:
        return False, f"An unexpected error occurred while injecting record: {e}"


if __name__ == "__main__":
    # Remove existing injection file if present
    if os.path.exists(INJECTION_FILE_PATH):
        try:
            os.remove(INJECTION_FILE_PATH)
        except Exception:
            pass

    # Load dataset once (faster) and handle errors
    try:
        df = pd.read_csv(TEST_SET_PATH)
    except FileNotFoundError:
        print(f"❌ Error: Could not find the test set at '{TEST_SET_PATH}'")
        raise SystemExit(1)
    except Exception as e:
        print(f"❌ Error reading test set: {e}")
        raise SystemExit(1)

    print("▶️ Starting automatic injector (no user input). Will randomly choose 'attack' or 'normal' every 2 seconds.")

    # Endless loop with a fixed 2 second delay
    while True:
        choice = random.choice(['attack', 'normal'])
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        success, message = inject_record(df, choice)
        if success:
            print(f"[{timestamp}]  {message}")
        else:
            # If chosen type not available, print warning and continue
            print(f"[{timestamp}]  {message}")

        # Sleep for the configured delay (2 seconds)
        time.sleep(SLEEP_SECONDS)
