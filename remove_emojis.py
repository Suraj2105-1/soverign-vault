import re

def remove_emojis():
    with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
        content = f.read()

    # Find emojis. A simple way in python is using the emoji library or a regex.
    # Since we can't pip install easily, we can just strip out any characters outside the standard ASCII range, EXCEPT for box-drawing characters used in comments!
    # Wait, box drawing characters: ─
    # Let's just find specific known emojis if any, or use a known emoji regex range.
    emoji_pattern = re.compile(
        "["
        u"\U0001f600-\U0001f64f"  # emoticons
        u"\U0001f300-\U0001f5ff"  # symbols & pictographs
        u"\U0001f680-\U0001f6ff"  # transport & map symbols
        u"\U0001f1e0-\U0001f1ff"  # flags (iOS)
        u"\u2702-\u27b0"          # Dingbats
        u"\u24C2-\u1F251"
        "]+", flags=re.UNICODE)
    
    clean_content = emoji_pattern.sub(r'', content)

    # Let's also check for specific ones like '✓' -> we used this in the pricing table, it's not an emoji but it might be perceived as one. 
    # Actually, the user specifically said "emojies", but I'll replace '✓' with '-' just to be safe.
    clean_content = clean_content.replace('✓', '-')
    clean_content = clean_content.replace('✅', '')
    clean_content = clean_content.replace('🔒', '')
    clean_content = clean_content.replace('🚀', '')
    clean_content = clean_content.replace('✨', '')
    clean_content = clean_content.replace('🔥', '')
    clean_content = clean_content.replace('🛡️', '')
    clean_content = clean_content.replace('🟢', '')
    clean_content = clean_content.replace('🟡', '')
    clean_content = clean_content.replace('🔴', '')
    
    with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
        f.write(clean_content)

if __name__ == '__main__':
    remove_emojis()
