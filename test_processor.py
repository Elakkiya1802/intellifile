
import json
from processor import process_file

file_path = input("Enter file path: ")

try:
    result = process_file(file_path)

    print("\nProcessing completed!")
    print(json.dumps(result, indent=4, default=str))

except Exception as e:
    print("Processing failed:", str(e))
