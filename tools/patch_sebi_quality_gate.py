def patch():
    # 1. Patch prepublish_gate.py
    with open('quality/prepublish_gate.py', 'r', encoding='utf-8') as f:
        content = f.read()

    target = '        res.blocks.append(f"generation failure / non-financial refusal: {gen_reason}")'
    addition = '''        res.blocks.append(f"generation failure / non-financial refusal: {gen_reason}")

    # SEBI regulatory compliance & numeric factuality gate (Q6)
    from quality.sebi_quality_gate import verify_sebi_rules
    sebi_ok, sebi_reason, sebi_rule = verify_sebi_rules(title, html, category=category, metadata=item)
    if not sebi_ok:
        res.blocks.append(sebi_reason)'''

    if target in content and 'verify_sebi_rules' not in content:
        content = content.replace(target, addition, 1)
        with open('quality/prepublish_gate.py', 'w', encoding='utf-8') as f:
            f.write(content)
        print("Patched quality/prepublish_gate.py")
    else:
        print("prepublish_gate.py already patched or target missing")

    # 2. Patch quality/publish_rules.py
    with open('quality/publish_rules.py', 'r', encoding='utf-8') as f:
        pr_content = f.read()

    if 'def check_sebi_rules' not in pr_content:
        sebi_func = '''

# ---- 7. SEBI regulatory compliance & numeric factuality gate (Q6) -----------------------------
def check_sebi_rules(title: str, content_html: str, category: str = "", metadata: Optional[Dict[str, Any]] = None) -> Tuple[bool, str]:
    """Validates draft text against SEBI ICDR rules table (data/rules_sebi.json).
    Blocks publishing if an unbacked, illegal, or erroneous numeric claim is made."""
    from quality.sebi_quality_gate import verify_sebi_rules
    ok, reason, _ = verify_sebi_rules(title, content_html, category=category, metadata=metadata)
    return ok, reason
'''
        pr_content += sebi_func
        with open('quality/publish_rules.py', 'w', encoding='utf-8') as f:
            f.write(pr_content)
        print("Patched quality/publish_rules.py")
    else:
        print("quality/publish_rules.py already patched")

if __name__ == '__main__':
    patch()
