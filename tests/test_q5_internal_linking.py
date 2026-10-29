import os
import csv
import json
import pytest
from seo.internal_linker import InternalLinker, GENERIC_STOP_ANCHORS

@pytest.fixture(scope="module")
def linker():
    return InternalLinker()

def test_proposal_csv_exists_and_complete():
    csv_path = 'data/internal_linking_proposal.csv'
    assert os.path.exists(csv_path), "Proposal CSV must exist"
    with open(csv_path, 'r', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1343, f"Expected 1343 proposals, got {len(rows)}"

def test_no_noindex_or_301_links_proposed(linker):
    csv_path = 'data/internal_linking_proposal.csv'
    with open(csv_path, 'r', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    for r in rows:
        pid = r['post_id']
        for col in ('hub_url', 'guide_url', 'related_post_1_url', 'related_post_2_url'):
            url = r[col].strip()
            if url:
                assert linker.is_url_safe(url), f"Post {pid} proposed unsafe/noindex URL in {col}: {url}"
                assert url != r['post_url'], f"Post {pid} has self-link in {col}: {url}"

def test_link_density_constraint():
    csv_path = 'data/internal_linking_proposal.csv'
    with open(csv_path, 'r', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    for r in rows:
        pid = r['post_id']
        words = int(r['word_count'])
        proposed_count = int(r['total_proposed_links'])
        max_allowed = int(r['max_links_allowed'])
        assert proposed_count <= max_allowed, f"Post {pid} exceeded link density: {proposed_count} > {max_allowed} (words={words})"

def test_descriptive_anchors_no_generic():
    csv_path = 'data/internal_linking_proposal.csv'
    with open(csv_path, 'r', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    for r in rows:
        pid = r['post_id']
        for col in ('hub_anchor', 'guide_anchor', 'related_post_1_anchor', 'related_post_2_anchor'):
            anchor = r[col].strip().lower()
            if anchor:
                assert anchor not in GENERIC_STOP_ANCHORS, f"Post {pid} has generic stop anchor in {col}: {anchor}"
                assert len(anchor.split()) >= 2, f"Post {pid} anchor too short: {anchor}"

def test_determinism_and_reproducibility(linker):
    if not linker.posts_cache:
        pytest.skip("linker.posts_cache is empty (data/all_wp_posts_cache.json absent)")
    sample = linker.posts_cache[0]
    p_item = linker.posts_by_id[sample['id']]
    res1 = linker.generate_linking_proposal_for_post(p_item)
    res2 = linker.generate_linking_proposal_for_post(p_item)
    assert res1 == res2, "Linker must be strictly deterministic"
