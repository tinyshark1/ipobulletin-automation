import os
import csv
import json
import pytest

def test_ai_visibility_questions_structure():
    csv_path = 'data/ai_visibility_questions_30.csv'
    assert os.path.exists(csv_path), f"{csv_path} must exist"

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = list(csv.reader(f))

    assert len(reader) == 31, f"Expected header + 30 questions, got {len(reader)}"
    headers = reader[0]
    expected_headers = ['question', 'engine', 'date', 'cited yes/no', 'our URL', 'notes']
    assert headers == expected_headers, f"Headers mismatch: {headers} vs {expected_headers}"

    # Verify each row has 6 non-empty values
    for idx, row in enumerate(reader[1:], 1):
        assert len(row) == 6, f"Row {idx} has {len(row)} columns, expected 6"
        assert row[0].strip(), f"Row {idx} question cannot be empty"
        assert row[1] in ('Gemini', 'ChatGPT', 'Perplexity'), f"Row {idx} engine invalid: {row[1]}"
        assert row[2] == '2026-10-22', f"Row {idx} date invalid: {row[2]}"
        assert row[3] in ('Yes', 'No'), f"Row {idx} cited must be Yes or No"
        assert row[4].startswith('https://ipobulletin.com/'), f"Row {idx} URL must be ipobulletin: {row[4]}"

def test_seo_baseline_computed_stats():
    json_path = 'data/seo_baseline_computed_stats.json'
    assert os.path.exists(json_path), f"{json_path} must exist"

    with open(json_path, 'r', encoding='utf-8') as f:
        stats = json.load(f)

    assert stats['total_posts'] == 1343
    assert stats['title_stats']['avg_len'] > 50
    assert stats['internal_links']['total'] > 500
    assert stats['internal_links']['orphans'] > 1000, "Expected orphan posts count > 1000"
    assert stats['word_count_stats']['avg_words'] > 500

def test_seo_baseline_report_exists():
    report_path = 'h-a-exchange/antigravity-notes/for-review/SEO_BASELINE_2026-10.md'
    assert os.path.exists(report_path), f"{report_path} must exist"
    with open(report_path, 'r', encoding='utf-8') as f:
        content = f.read()
    assert 'Executive Summary' in content
    assert 'Internal Linking & Orphan Pages' in content
    assert 'Ranked Actionable Fix List' in content
