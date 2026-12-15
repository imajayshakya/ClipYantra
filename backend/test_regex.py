import re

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

# Test with DOTALL and non-greedy
pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
match = re.search(pattern, raw_output, re.DOTALL)
print('Non-greedy match:', 'found' if match else 'not found')
if match:
    print(match.group(1)[:100])

# Test with greedy
pattern2 = r'```(?:json)?\s*(\{.*\})\s*```'
match2 = re.search(pattern2, raw_output, re.DOTALL)
print('Greedy match:', 'found' if match2 else 'not found')
if match2:
    print(match2.group(1)[:100])

# Test with explicit newlines
pattern3 = r'```(?:json)?\s*(\{[\s\S]*\})\s*```'
match3 = re.search(pattern3, raw_output)
print('Explicit match:', 'found' if match3 else 'not found')
if match3:
    print(match3.group(1)[:100])