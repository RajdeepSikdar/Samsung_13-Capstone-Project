# injector.py (version 3, with randomization)

import pandas as pd
import json
import time
import os

TEST_SET_PATH = 'UNSW_NB15_testing-set.csv'
INJECTION_FILE_PATH = 'threat_to_inject.json'

def inject_record(record_type='attack'):
    """
    Finds a specific type of record from the test set and writes it to a JSON file.
    :param record_type: 'attack' or 'normal'
    """
    print(f"Reading the test dataset to find a random '{record_type}' record...")
    
    try:
        df = pd.read_csv(TEST_SET_PATH)
        record = None

        if record_type == 'attack':
            # Find a 'DoS' attack record
            attack_records = df[df['attack_cat'] == 'DoS']
            if not attack_records.empty:
                record = attack_records.sample(1).iloc[0] # Get a random DoS record
            else:
                print("Error: Could not find any 'DoS' attack records in the test set.")
                return

        else: # 'normal'
            # Find a normal record (label == 0)
            normal_records = df[df['label'] == 0]
            if not normal_records.empty:
                # --- THIS IS THE FIX: Select one random normal record ---
                record = normal_records.sample(1).iloc[0]
            else:
                print("Error: Could not find any 'Normal' records in the test set.")
                return

        # Convert the record to a dictionary
        data_to_inject = record.to_dict()
        
        # Write the dictionary to a JSON file
        with open(INJECTION_FILE_PATH, 'w') as f:
            json.dump(data_to_inject, f)
            
        print(f"✅ Injected a random '{record_type}' record into '{INJECTION_FILE_PATH}'.")
        print("Your detector should now see and analyze this record.")

    except FileNotFoundError:
        print(f"❌ Error: Could not find the test set at '{TEST_SET_PATH}'")
    except Exception as e:
        print(f"An error occurred: {e}")


if __name__ == "__main__":
    if os.path.exists(INJECTION_FILE_PATH):
        os.remove(INJECTION_FILE_PATH)
    
    while True:
        choice = input("What type of record would you like to inject? (attack/normal): ").lower().strip()
        if choice in ['attack', 'normal']:
            inject_record(choice)
            break
        else:
            print("Invalid choice. Please type 'attack' or 'normal'.")