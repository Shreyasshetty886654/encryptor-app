import math
import base64

def encrypted_length(text):
    N = len(text.encode('utf-8'))  # original text bytes
    block_size = 16
    # Step 1: padding to multiple of 16
    padded_length = math.ceil(N / block_size) * block_size
    # Step 2: add 16-byte IV
    total_bytes = padded_length + 16
    # Step 3: base64 encoding
    base64_length = math.ceil(total_bytes * 4 / 3)
    return base64_length

# Example usage
texts = ["Hello", "a"*50, "a"*100, "a"*200]

for t in texts:
    print(f"{len(t)} characters -> approx encrypted text length: {encrypted_length(t)}")
