import re
import json

# Exact string from the test
raw_output = """```json
{
    "characters": [{"name": "Hero", "archetype": "protagonist"}],
    "beats": [
        {"act_number": 1, "beat_number": 1, "title": "Beat 1"},
        {"act_number": 2, "beat_number": 1, "title": "Beat 2"},
        {"act_number": 3, "beat_number": 1, "title": "Beat 3"},
        {"act_number": 1, "beat_number": 2, "title": "Beat 4"},
        {"act_number": 2, "beat_number": 2, "title": "Beat 5"},
    ]
}
```"""

print("Raw output:")
print(repr(raw_output))
print()

# Test with the exact pattern from the code
pattern = r'```(?:json)?\s*(\{.*\})\s*```'
match = re.search(pattern, raw_output, re.DOTALL)
print('Match:', 'found' if match else 'not found')
if match:
    print('Group 1:', repr(match.group(1)[:100]))
    try:
        parsed = json.loads(match.group(1))
        print("Parsed successfully!")
        print(parsed)
    except json.JSONDecodeError as e:
        print(f"JSON Decode Error: {e}")
        print("Problem at position:", e.pos)
        print("Context:", repr(match.group(1)[max(0,e.pos-50):e.pos+50]))
else:
    print("No match found")