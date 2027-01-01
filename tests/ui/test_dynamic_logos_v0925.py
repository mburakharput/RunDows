from pathlib import Path
import io
import tempfile

from rundows.utils.logo import index_lookup, normalized, safe_key, fetch_icon

INDEX = [
    {'title': 'Git', 'slug': 'git', 'hex': 'F05032'},
    {'title': 'Google Chrome', 'slug': 'googlechrome', 'hex': '4285F4'},
    {'title': 'Microsoft', 'slug': 'microsoft', 'hex': '000000'},
]


def test_exact_match_only():
    assert index_lookup(INDEX, 'Git', 'Git.Git')[0] == 'git'
    assert index_lookup(INDEX, 'Google Chrome', 'Google.Chrome')[0] == 'googlechrome'
    assert index_lookup(INDEX, '.NET Runtime', 'Microsoft.DotNet.Runtime.8') is None
    assert index_lookup(INDEX, 'GitHub Desktop', 'GitHub.GitHubDesktop') is None


def test_explicit_id_overrides_title():
    assert index_lookup([], '7-Zip', '7zip.7zip', {'7zip.7zip': ('7zip', '#123456')}) == ('7zip', '#123456')


def test_ambiguous_title_does_not_guess():
    assert index_lookup(INDEX + [INDEX[0]], 'Git', 'Other.Git') is None


def test_cache_key_distinguishes_source():
    assert safe_key('winget', 'Foo.Bar') != safe_key('GitHub', 'Foo.Bar')


def test_network_icon_validation_and_cache():
    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self, *args): return b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M1 1"/></svg>'
    with tempfile.TemporaryDirectory() as tmp:
        path = fetch_icon(Path(tmp), 'git', '#F05032', lambda *args, **kwargs: FakeResponse())
        assert path.exists()
        assert 'fill="#F05032"' in path.read_text()
        assert fetch_icon(Path(tmp), 'git', '#F05032', lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError())) == path
