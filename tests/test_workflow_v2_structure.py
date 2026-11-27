"""v2 工作流结构校验：节点/边/分类句柄/变量引用。

运行：python -m pytest tests/test_workflow_v2_structure.py -q
依赖 PyYAML；未安装时自动跳过。
"""
from pathlib import Path

import pytest

yaml = pytest.importorskip('yaml')

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / 'docs' / 'student_agent_workflow_v2.yaml'


@pytest.fixture(scope='module')
def graph():
    data = yaml.safe_load(WORKFLOW.read_text(encoding='utf-8'))
    return data['workflow']['graph']


def test_node_ids_unique_and_edges_resolve(graph):
    nodes = graph['nodes']
    ids = [node['id'] for node in nodes]
    assert len(ids) == len(set(ids)), f'节点 ID 重复: {ids}'

    node_ids = set(ids)
    for edge in graph['edges']:
        assert edge['source'] in node_ids, f"边 {edge['id']} 的 source 不存在"
        assert edge['target'] in node_ids, f"边 {edge['id']} 的 target 不存在"


def test_classifier_handles_resolve(graph):
    nodes = {node['id']: node for node in graph['nodes']}
    classifier = nodes['question_classifier']['data']
    classes = {item['id'] for item in classifier['classes']}
    handles = {
        edge['sourceHandle']
        for edge in graph['edges']
        if edge['source'] == 'question_classifier'
    }
    assert handles <= classes, f'分类器存在无对应 class 的分支: {handles - classes}'
    assert classes - handles == set(), f'分类器存在未接边的 class: {classes - handles}'


def test_all_nodes_reachable_from_start(graph):
    outgoing = {}
    for edge in graph['edges']:
        outgoing.setdefault(edge['source'], []).append(edge['target'])

    seen = set()
    stack = ['start']
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        stack.extend(outgoing.get(current, []))

    all_ids = {node['id'] for node in graph['nodes']}
    assert all_ids <= seen, f'存在从 start 不可达的节点: {all_ids - seen}'
