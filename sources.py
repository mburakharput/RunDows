"""RunDows software discovery sources. Listing is not a security endorsement."""
from urllib.parse import quote

SOURCE_GROUPS = {
    "Paket yöneticileri": {
        "Winget (uygulama içi)": None,
        "Microsoft Store": "https://apps.microsoft.com/search?query={query}",
        "GitHub depoları": "https://github.com/search?q={query}&type=repositories",
        "Chocolatey paketleri": "https://community.chocolatey.org/packages?q={query}",
        "Scoop paketleri": "https://scoop.sh/#/apps?q={query}",
    },
    "Resmî ve açık kaynak": {
        "Resmî geliştirici sitesini ara": "https://www.google.com/search?q={query}%20official%20download",
        "SourceForge": "https://www.google.com/search?q=site%3Asourceforge.net%20{query}",
        "FossHub": "https://www.google.com/search?q=site%3Afosshub.com%20{query}",
    },
    "Üçüncü taraf kataloglar": {
        "3. kaynak · MajorGeeks": "https://www.google.com/search?q=site%3Amajorgeeks.com%20{query}",
        "3. kaynak · Softpedia": "https://www.google.com/search?q=site%3Asoftpedia.com%20{query}",
        "3. kaynak · FileHippo": "https://www.google.com/search?q=site%3Afilehippo.com%20{query}",
        "3. kaynak · FileHorse": "https://www.google.com/search?q=site%3Afilehorse.com%20{query}",
        "3. kaynak · Uptodown": "https://www.google.com/search?q=site%3Auptodown.com%20{query}",
        "3. kaynak · Gezginler (Türkiye)": "https://www.google.com/search?q=site%3Agezginler.net%20{query}",
        "3. kaynak · ÜcretsizProgram (Türkiye)": "https://www.google.com/search?q=site%3Aucretsizprogram.org%20{query}",
        "3. kaynak · Fullindir.com (doğrulanmamış)": "https://www.google.com/search?q=site%3Afullindir.com%20{query}",
        "3. kaynak · FullProgramlarIndir.net (doğrulanmamış)": "https://www.google.com/search?q=site%3Afullprogramlarindir.net%20{query}",
        "3. kaynak · WarezTurkey.me (doğrulanmamış)": "https://www.google.com/search?q=site%3Awarezturkey.me%20{query}",
    },
}
SEARCH_PROVIDERS = {k: v for group in SOURCE_GROUPS.values() for k, v in group.items()}

def providers_in_group(group):
    return tuple(SOURCE_GROUPS.get(group, {}))

def discovery_url(provider, query):
    if provider not in SEARCH_PROVIDERS or not SEARCH_PROVIDERS[provider]:
        raise ValueError('Web arama kaynağı seçilmedi')
    query = query.strip()
    if not 2 <= len(query) <= 120 or any(ord(c) < 32 for c in query):
        raise ValueError('Arama için 2-120 karakter kullan')
    return SEARCH_PROVIDERS[provider].format(query=quote(query, safe=''))

def is_external_unverified(provider):
    return provider.startswith('3. kaynak') or provider in {'Resmî geliştirici sitesini ara', 'GitHub depoları', 'Fullindir.com (üçüncü taraf)'}
