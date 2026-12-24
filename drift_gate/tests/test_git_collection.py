"""Actual Git inputs, not pre-decoded path mocks."""
import json
import os
import subprocess
import sys

import pytest

from drift_gate.adapters.git.client import GitAdapter, GitInputError, _parse_name_status
from drift_gate.core.engine import run
from drift_gate.core.models.policy import Policy


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True)


def repository(tmp_path):
    git(tmp_path, 'init', '-q')
    git(tmp_path, 'config', 'user.name', 'Fixture')
    git(tmp_path, 'config', 'user.email', 'fixture@example.invalid')
    (tmp_path / 'seed').write_text('first')
    git(tmp_path, 'add', '.')
    git(tmp_path, 'commit', '-qm', 'seed')
    return tmp_path


@pytest.mark.parametrize('name', ['결제.py', 'space name.py', ' trailing.py ', 'quote".py', 'tab\t.py', 'line\n.py', 'literal[1].py'])
def test_exact_path_and_patch_are_independent_of_quote_configuration(tmp_path, name):
    if os.name == 'nt' and any(c in name for c in '"\t\n') or (os.name == 'nt' and name.endswith(' ')):
        pytest.skip('Windows disallows this filename')
    root = repository(tmp_path)
    (root / 'src/routes').mkdir(parents=True)
    path = root / 'src/routes' / name
    path.write_text('value = 1\n')
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'route')
    path.write_text('value = 2\n')
    policy = Policy.from_dict({'rules':[{'id':'docs', 'when':{'any_changed':['src/routes/**']},
      'require':{'groups':[{'name':'spec','any_changed':['docs/spec.md']}]}, 'severity':'blocker'}]})
    for quoted in ['true','false']:
        git(root, 'config', 'core.quotePath', quoted)
        files = GitAdapter(root).get_changed_files('HEAD')
        assert files[0].path == 'src/routes/' + name
        assert '+value = 2' in files[0].patch
        assert run(files, policy=policy).result == 'fail'


def test_unicode_rename_retains_both_names(tmp_path):
    root = repository(tmp_path)
    (root / '이전.py').write_text('value = 1\n')
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'old')
    (root / '이전.py').rename(root / '새 이름.py')
    git(root, 'add', '-A')
    file = GitAdapter(root).get_changed_files('HEAD')[0]
    assert file.status == 'renamed' and file.previous_path == '이전.py' and file.path == '새 이름.py'
    assert 'rename' in file.patch


def test_bad_base_is_never_replaced_or_reported_as_empty(tmp_path):
    root = repository(tmp_path)
    (root / 'seed').write_text('changed')
    with pytest.raises(GitInputError): GitAdapter(root).get_changed_files('missing-ref')
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'second')
    with pytest.raises(GitInputError): GitAdapter(root).get_changed_files('missing-ref')
    assert GitAdapter(root).get_changed_files('HEAD') == []


@pytest.mark.parametrize('command', ['check', 'review', 'self-audit'])
@pytest.mark.parametrize('in_repository', [True, False])
def test_cli_bad_base_exits_as_input_error(tmp_path, command, in_repository):
    root = repository(tmp_path) if in_repository else tmp_path
    (root / 'checklist.md').write_text('# Empty checklist\n', encoding='utf-8')
    flags = ['--format', 'json', '--fail-on', 'low'] if command == 'review' else ['--json']
    if command == 'self-audit': flags += ['--checklist', 'checklist.md']
    result = subprocess.run([sys.executable, '-c', 'from drift_gate.adapters.cli.runner import run_cli; run_cli()',
      command, '--base', 'missing-ref', *flags], cwd=root, text=True, encoding='utf-8', capture_output=True, timeout=20)
    assert result.returncode == 2
    assert json.loads(result.stdout)['error']['code'] == 'input_error'


@pytest.mark.parametrize('command', ['review', 'self-audit'])
def test_cli_timeout_is_an_error_and_empty_input_is_structured(tmp_path, monkeypatch, capsys, command):
    from drift_gate.adapters.cli.runner import run_cli
    root = repository(tmp_path)
    monkeypatch.chdir(root)
    (root / 'checklist.md').write_text('# Empty checklist\n', encoding='utf-8')
    flags = ['--format', 'json'] if command == 'review' else ['--json', '--checklist', 'checklist.md']
    with pytest.raises(SystemExit) as done:
        run_cli([command, '--base', 'HEAD', *flags])
    assert done.value.code == 0
    payload = json.loads(capsys.readouterr().out)
    assert 'error' not in payload
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired('git', 30)
    monkeypatch.setattr(subprocess, 'check_output', timeout)
    with pytest.raises(SystemExit) as failed:
        run_cli([command, '--base', 'HEAD', *flags])
    assert failed.value.code == 2
    assert json.loads(capsys.readouterr().out)['error']['code'] == 'input_error'


def test_review_uses_collected_patches_and_rejects_unreadable_source(tmp_path, monkeypatch, capsys):
    from pathlib import Path

    from drift_gate.adapters.cli.runner import run_cli
    root = repository(tmp_path)
    source = root / 'code.py'
    source.write_text('def example():\n    return 1\n', encoding='utf-8')
    git(root, 'add', '.')
    monkeypatch.chdir(root)
    original = subprocess.check_output
    def bounded_git(args, **kwargs):
        assert args[:2] == ['git', '--literal-pathspecs']
        assert kwargs['timeout'] == 30
        return original(args, **kwargs)
    monkeypatch.setattr(subprocess, 'check_output', bounded_git)
    with pytest.raises(SystemExit) as done:
        run_cli(['review', '--base', 'HEAD', '--format', 'json'])
    assert done.value.code == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out)['review']['files_reviewed'] == ['code.py']
    # Decision 2026-10-21 #4: one deprecation release on stderr only; stdout JSON and exit code are unchanged.
    assert '다음 버전에서 제거' in captured.err
    original_read = Path.read_text
    def unreadable(path, *args, **kwargs):
        if path.name == 'code.py': raise PermissionError('fixture')
        return original_read(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'read_text', unreadable)
    with pytest.raises(SystemExit) as failed:
        run_cli(['review', '--base', 'HEAD', '--format', 'json'])
    assert failed.value.code == 2
    assert json.loads(capsys.readouterr().out)['error']['code'] == 'input_error'


@pytest.mark.parametrize('content', [b'M\0truncated', b'M\0\xff\0', b'R100\0one\0'])
def test_unsupported_or_partial_paths_are_input_errors(content):
    with pytest.raises(GitInputError): _parse_name_status(content)


def test_git_timeout_is_not_an_empty_diff(tmp_path, monkeypatch):
    def timeout(*args, **kwargs): raise subprocess.TimeoutExpired('git', 30)
    monkeypatch.setattr(subprocess, 'check_output', timeout)
    with pytest.raises(GitInputError): GitAdapter(tmp_path).get_changed_files()


# 사용자가 ~/.gitconfig나 저장소에 둘 수 있는 표시 설정. 값은 모두 `git diff` 출력 bytes를 바꾼다.
DISPLAY_SETTINGS = [
    ('color.ui', 'always'), ('color.diff', 'always'), ('diff.noprefix', 'true'), ('diff.mnemonicPrefix', 'true'),
    ('diff.context', '0'), ('diff.interHunkContext', '50'), ('diff.algorithm', 'histogram'),
    ('diff.suppressBlankEmpty', 'true'),
]


def migration_repository(tmp_path):
    root = repository(tmp_path)
    (root / 'db').mkdir()
    (root / 'db/1.sql').write_text('CREATE TABLE a (id int);\n\nCREATE TABLE b (id int);\n')
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'schema')
    return root


def migration_policy():
    return Policy.from_dict({'rules': [{'id': 'schema-docs',
        'when': {'any_changed': ['db/**'], 'min_change_intensity': 'db-schema-change'},
        'require': {'groups': [{'name': 'schema', 'any_changed': ['docs/schema.md']}]}, 'severity': 'blocker'}]})


@pytest.mark.parametrize('key,value', DISPLAY_SETTINGS)
@pytest.mark.parametrize('after,expected', [
    ('CREATE TABLE a (id int);\n\nDROP TABLE b;\n', 'fail'),
    ('-- note\nCREATE TABLE a (id int);\n\nCREATE TABLE b (id int);\n', 'pass'),
])
def test_user_display_settings_change_neither_patch_nor_verdict(tmp_path, key, value, after, expected):
    root = migration_repository(tmp_path)
    (root / 'db/1.sql').write_text(after)
    plain = GitAdapter(root).get_changed_files('HEAD')
    assert run(plain, policy=migration_policy()).result == expected
    git(root, 'config', key, value)
    adapter = GitAdapter(root)
    configured = adapter.get_changed_files('HEAD')
    assert [file.patch for file in configured] == [file.patch for file in plain]
    assert run(configured, policy=migration_policy()).result == expected


def test_quoted_path_setting_does_not_change_the_patch(tmp_path):
    # 한글 경로를 그대로 보려고 core.quotePath를 끄는 사용자가 많다. patch 머리글의 경로가 달라지면
    # 같은 변경인데도 입력 해시가 사용자마다 다르다.
    root = migration_repository(tmp_path)
    source = root / '설정.txt'
    source.write_text('before\n', encoding='utf-8')
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'settings')
    source.write_text('after\n', encoding='utf-8')
    adapters = [GitAdapter(root), GitAdapter(root)]
    plain = adapters[0].get_changed_files('HEAD')
    git(root, 'config', 'core.quotePath', 'false')
    configured = adapters[1].get_changed_files('HEAD')
    assert [file.patch for file in configured] == [file.patch for file in plain]
    assert adapters[1].provenance['snapshot_sha256'] == adapters[0].provenance['snapshot_sha256']


def test_settings_that_describe_the_working_tree_stay_in_effect(tmp_path):
    root = migration_repository(tmp_path)
    ignore = tmp_path / 'personal-ignore'
    ignore.write_text('scratch.txt\npersonal-ignore\n')
    git(root, 'config', 'core.excludesFile', str(ignore))
    (root / 'scratch.txt').write_text('local note')
    adapter = GitAdapter(root)
    adapter.get_changed_files('HEAD')
    assert adapter.provenance['untracked_skipped'] == []
