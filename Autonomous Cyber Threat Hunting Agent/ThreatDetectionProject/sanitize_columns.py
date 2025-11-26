# sanitize_columns.py

INPUT_FILE = 'training_columns.txt'
OUTPUT_FILE = 'training_columns_clean.txt'

try:
    with open(INPUT_FILE, 'r') as f_in, open(OUTPUT_FILE, 'w') as f_out:
        for line in f_in:
            original_col = line.strip()
            # Replace all hyphens with underscores ONLY in protocol names
            if original_col.startswith('proto_'):
                # Split 'proto_' from the rest, clean, and rejoin
                parts = original_col.split('_', 1)
                cleaned_name = parts[0] + '_' + parts[1].replace('-', '_')
                f_out.write(f"{cleaned_name}\n")
            else:
                f_out.write(f"{original_col}\n")
    
    print(f"✅ Successfully created clean columns file: {OUTPUT_FILE}")

except FileNotFoundError:
    print(f"❌ Error: The input file '{INPUT_FILE}' was not found.")