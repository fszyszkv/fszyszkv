#!/usr/bin/env python3
"""Odświeża sekcję "Tech Stack" w README profilu GitHub.

Jak to działa:
  * Lista bazowa (BASE_*) to technologie, które mają być widoczne zawsze.
  * Języki wykrywane są automatycznie z publicznych repozytoriów (API /languages).
  * Pozostałe technologie (AI, DevOps, bazy danych) wykrywane są po tematach
    (topics) repozytoriów, np. topic "postgresql" dodaje badge PostgreSQL.
  * Nowe pozycje dopisują się same, bez duplikatów.
"""

import json
import os
import re
import urllib.error
import urllib.request

README = "README.md"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
OWNER = os.environ.get("GH_OWNER", "fszyszkv")

# Język musi stanowić co najmniej tyle procent całego kodu, żeby trafić na listę.
LANGUAGE_MIN_SHARE = 0.02

# ---------------------------------------------------------------------------
# Katalog technologii: nazwa -> (etykieta, kolor HEX, logo simple-icons, kolor logo)
# ---------------------------------------------------------------------------

CATALOG = {
    # Języki i frameworki
    "Python": ("Python", "3776AB", "python", "white"),
    "Rust": ("Rust", "000000", "rust", "white"),
    "JavaScript": ("JavaScript", "F7DF1E", "javascript", "black"),
    "Node.js": ("Node.js", "5FA04E", "nodedotjs", "white"),
    "TypeScript": ("TypeScript", "3178C6", "typescript", "white"),
    "Swift": ("Swift", "F05138", "swift", "white"),
    "Go": ("Go", "00ADD8", "go", "white"),
    "Java": ("Java", "007396", "openjdk", "white"),
    "Kotlin": ("Kotlin", "7F52FF", "kotlin", "white"),
    "C": ("C", "A8B9CC", "c", "black"),
    "C++": ("C++", "00599C", "cplusplus", "white"),
    "C#": ("C%23", "239120", "sharp", "white"),
    "Ruby": ("Ruby", "CC342D", "ruby", "white"),
    "PHP": ("PHP", "777BB4", "php", "white"),
    "Dart": ("Dart", "0175C2", "dart", "white"),
    "HTML": ("HTML5", "E34F26", "html5", "white"),
    "CSS": ("CSS3", "1572B6", "css3", "white"),
    "Shell": ("Shell", "4EAA25", "gnubash", "white"),
    "Lua": ("Lua", "2C2D72", "lua", "white"),
    "Haskell": ("Haskell", "5D4F85", "haskell", "white"),
    "Elixir": ("Elixir", "4B275F", "elixir", "white"),
    "Scala": ("Scala", "DC322F", "scala", "white"),
    "Zig": ("Zig", "F7A41D", "zig", "black"),
    "FastAPI": ("FastAPI", "009688", "fastapi", "white"),
    "React": ("React", "61DAFB", "react", "black"),
    "Next.js": ("Next.js", "000000", "nextdotjs", "white"),
    "Vue": ("Vue.js", "4FC08D", "vuedotjs", "white"),
    "Django": ("Django", "092E20", "django", "white"),
    "Flask": ("Flask", "000000", "flask", "white"),
    "Svelte": ("Svelte", "FF3E00", "svelte", "white"),
    "Tailwind CSS": ("Tailwind%20CSS", "06B6D4", "tailwindcss", "white"),
    # AI / ML
    "OpenAI": ("OpenAI", "000000", "openai", "white"),
    "DeepSeek": ("DeepSeek", "4D6BFE", "deepseek", "white"),
    "LangChain": ("LangChain", "1C3C3C", "langchain", "white"),
    "PyTorch": ("PyTorch", "EE4C2C", "pytorch", "white"),
    "TensorFlow": ("TensorFlow", "FF6F00", "tensorflow", "white"),
    "Hugging Face": ("Hugging%20Face", "FFD21E", "huggingface", "black"),
    "Anthropic": ("Anthropic", "191919", "anthropic", "white"),
    "Gemini": ("Gemini", "8E75B2", "googlegemini", "white"),
    "Ollama": ("Ollama", "000000", "ollama", "white"),
    # DevOps / Cloud
    "Docker": ("Docker", "2496ED", "docker", "white"),
    "GitHub Actions": ("GitHub%20Actions", "2088FF", "githubactions", "white"),
    "Oracle Cloud": ("Oracle%20Cloud", "C74634", "oracle", "white"),
    "Render": ("Render", "000000", "render", "white"),
    "Kubernetes": ("Kubernetes", "326CE5", "kubernetes", "white"),
    "Terraform": ("Terraform", "7B42BC", "terraform", "white"),
    "AWS": ("AWS", "232F3E", "amazonwebservices", "white"),
    "Azure": ("Azure", "0078D4", "microsoftazure", "white"),
    "GCP": ("GCP", "4285F4", "googlecloud", "white"),
    "Vercel": ("Vercel", "000000", "vercel", "white"),
    "Cloudflare": ("Cloudflare", "F38020", "cloudflare", "white"),
    "Linux": ("Linux", "FCC624", "linux", "black"),
    "Nginx": ("Nginx", "009639", "nginx", "white"),
    "Git": ("Git", "F05032", "git", "white"),
    # Bazy danych
    "PostgreSQL": ("PostgreSQL", "4169E1", "postgresql", "white"),
    "MySQL": ("MySQL", "4479A1", "mysql", "white"),
    "SQLite": ("SQLite", "003B57", "sqlite", "white"),
    "MongoDB": ("MongoDB", "47A248", "mongodb", "white"),
    "Redis": ("Redis", "DC382D", "redis", "white"),
    "Supabase": ("Supabase", "3FCF8E", "supabase", "black"),
    "Firebase": ("Firebase", "FFCA28", "firebase", "black"),
    "Prisma": ("Prisma", "2D3748", "prisma", "white"),
    "ClickHouse": ("ClickHouse", "FFCC01", "clickhouse", "black"),
    "Neon": ("Neon", "00E599", "neon", "black"),
}

# Listy bazowe - zawsze widoczne, w tej kolejności.
BASE_LANGUAGES = ["Python", "Rust", "JavaScript", "Node.js"]
BASE_AI = ["OpenAI", "DeepSeek", "Gemini", "Ollama"]
BASE_DEVOPS = ["Docker", "GitHub Actions", "Oracle Cloud", "Render"]
BASE_DATABASES = ["PostgreSQL", "Neon"]

# Tematy (topics) repozytoriów -> technologia z katalogu.
TOPIC_MAP = {
    "python": "Python",
    "rust": "Rust",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "nodejs": "Node.js",
    "node": "Node.js",
    "typescript": "TypeScript",
    "swift": "Swift",
    "golang": "Go",
    "go": "Go",
    "java": "Java",
    "kotlin": "Kotlin",
    "cpp": "C++",
    "csharp": "C#",
    "ruby": "Ruby",
    "php": "PHP",
    "dart": "Dart",
    "html": "HTML",
    "css": "CSS",
    "shell": "Shell",
    "bash": "Shell",
    "lua": "Lua",
    "haskell": "Haskell",
    "elixir": "Elixir",
    "scala": "Scala",
    "zig": "Zig",
    "fastapi": "FastAPI",
    "react": "React",
    "nextjs": "Next.js",
    "next-js": "Next.js",
    "vue": "Vue",
    "django": "Django",
    "flask": "Flask",
    "svelte": "Svelte",
    "tailwindcss": "Tailwind CSS",
    "tailwind": "Tailwind CSS",
    "openai": "OpenAI",
    "gpt": "OpenAI",
    "deepseek": "DeepSeek",
    "langchain": "LangChain",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "huggingface": "Hugging Face",
    "anthropic": "Anthropic",
    "claude": "Anthropic",
    "gemini": "Gemini",
    "ollama": "Ollama",
    "docker": "Docker",
    "dockerfile": "Docker",
    "containers": "Docker",
    "github-actions": "GitHub Actions",
    "githubactions": "GitHub Actions",
    "ci-cd": "GitHub Actions",
    "oracle": "Oracle Cloud",
    "oracle-cloud": "Oracle Cloud",
    "oci": "Oracle Cloud",
    "render": "Render",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "terraform": "Terraform",
    "aws": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "google-cloud": "GCP",
    "vercel": "Vercel",
    "cloudflare": "Cloudflare",
    "linux": "Linux",
    "nginx": "Nginx",
    "git": "Git",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "mysql": "MySQL",
    "sqlite": "SQLite",
    "mongodb": "MongoDB",
    "mongo": "MongoDB",
    "redis": "Redis",
    "supabase": "Supabase",
    "firebase": "Firebase",
    "prisma": "Prisma",
    "clickhouse": "ClickHouse",
    "neon": "Neon",
    "neon-db": "Neon",
}

LANGUAGE_KEYS = {
    "Python", "Rust", "JavaScript", "Node.js", "TypeScript", "Swift", "Go",
    "Java", "Kotlin", "C", "C++", "C#", "Ruby", "PHP", "Dart", "HTML", "CSS",
    "Shell", "Lua", "Haskell", "Elixir", "Scala", "Zig",
}
AI_KEYS = {
    "OpenAI", "DeepSeek", "LangChain", "PyTorch", "TensorFlow", "Hugging Face",
    "Anthropic", "Gemini", "Ollama",
}
DEVOPS_KEYS = {
    "Docker", "GitHub Actions", "Oracle Cloud", "Render", "Kubernetes",
    "Terraform", "AWS", "Azure", "GCP", "Vercel", "Cloudflare", "Linux",
    "Nginx", "Git",
}
DATABASE_KEYS = {
    "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Supabase",
    "Firebase", "Prisma", "ClickHouse", "Neon",
}


def api(path):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "tech-stack-updater",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


# Logo, których shields.io nie ma w swojej bibliotece - wklejone jako data URI
# (biała wersja ikony simple-icons).
CUSTOM_LOGOS = {
    "OpenAI": "data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyBmaWxsPSIjZmZmIiByb2xlPSJpbWciIHZpZXdCb3g9IjAgMCAyNCAyNCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cGF0aCBkPSJNMjIuMjgxOSA5LjgyMTFhNS45ODQ3IDUuOTg0NyAwIDAgMC0uNTE1Ny00LjkxMDggNi4wNDYyIDYuMDQ2MiAwIDAgMC02LjUwOTgtMi45QTYuMDY1MSA2LjA2NTEgMCAwIDAgNC45ODA3IDQuMTgxOGE1Ljk4NDcgNS45ODQ3IDAgMCAwLTMuOTk3NyAyLjkgNi4wNDYyIDYuMDQ2MiAwIDAgMCAuNzQyNyA3LjA5NjYgNS45OCA1Ljk4IDAgMCAwIC41MTEgNC45MTA3IDYuMDUxIDYuMDUxIDAgMCAwIDYuNTE0NiAyLjkwMDFBNS45ODQ3IDUuOTg0NyAwIDAgMCAxMy4yNTk5IDI0YTYuMDU1NyA2LjA1NTcgMCAwIDAgNS43NzE4LTQuMjA1OCA1Ljk4OTQgNS45ODk0IDAgMCAwIDMuOTk3Ny0yLjkwMDEgNi4wNTU3IDYuMDU1NyAwIDAgMC0uNzQ3NS03LjA3Mjl6bS05LjAyMiAxMi42MDgxYTQuNDc1NSA0LjQ3NTUgMCAwIDEtMi44NzY0LTEuMDQwOGwuMTQxOS0uMDgwNCA0Ljc3ODMtMi43NTgyYS43OTQ4Ljc5NDggMCAwIDAgLjM5MjctLjY4MTN2LTYuNzM2OWwyLjAyIDEuMTY4NmEuMDcxLjA3MSAwIDAgMSAuMDM4LjA1MnY1LjU4MjZhNC41MDQgNC41MDQgMCAwIDEtNC40OTQ1IDQuNDk0NHptLTkuNjYwNy00LjEyNTRhNC40NzA4IDQuNDcwOCAwIDAgMS0uNTM0Ni0zLjAxMzdsLjE0Mi4wODUyIDQuNzgzIDIuNzU4MmEuNzcxMi43NzEyIDAgMCAwIC43ODA2IDBsNS44NDI4LTMuMzY4NXYyLjMzMjRhLjA4MDQuMDgwNCAwIDAgMS0uMDMzMi4wNjE1TDkuNzQgMTkuOTUwMmE0LjQ5OTIgNC40OTkyIDAgMCAxLTYuMTQwOC0xLjY0NjR6TTIuMzQwOCA3Ljg5NTZhNC40ODUgNC40ODUgMCAwIDEgMi4zNjU1LTEuOTcyOFYxMS42YS43NjY0Ljc2NjQgMCAwIDAgLjM4NzkuNjc2NWw1LjgxNDQgMy4zNTQzLTIuMDIwMSAxLjE2ODVhLjA3NTcuMDc1NyAwIDAgMS0uMDcxIDBsLTQuODMwMy0yLjc4NjVBNC41MDQgNC41MDQgMCAwIDEgMi4zNDA4IDcuODcyem0xNi41OTYzIDMuODU1OEwxMy4xMDM4IDguMzY0IDE1LjExOTIgNy4yYS4wNzU3LjA3NTcgMCAwIDEgLjA3MSAwbDQuODMwMyAyLjc5MTNhNC40OTQ0IDQuNDk0NCAwIDAgMS0uNjc2NSA4LjEwNDJ2LTUuNjc3MmEuNzkuNzkgMCAwIDAtLjQwNy0uNjY3em0yLjAxMDctMy4wMjMxbC0uMTQyLS4wODUyLTQuNzczNS0yLjc4MThhLjc3NTkuNzc1OSAwIDAgMC0uNzg1NCAwTDkuNDA5IDkuMjI5N1Y2Ljg5NzRhLjA2NjIuMDY2MiAwIDAgMSAuMDI4NC0uMDYxNWw0LjgzMDMtMi43ODY2YTQuNDk5MiA0LjQ5OTIgMCAwIDEgNi42ODAyIDQuNjZ6TTguMzA2NSAxMi44NjNsLTIuMDItMS4xNjM4YS4wODA0LjA4MDQgMCAwIDEtLjAzOC0uMDU2N1Y2LjA3NDJhNC40OTkyIDQuNDk5MiAwIDAgMSA3LjM3NTctMy40NTM3bC0uMTQyLjA4MDVMOC43MDQgNS40NTlhLjc5NDguNzk0OCAwIDAgMC0uMzkyNy42ODEzem0xLjA5NzYtMi4zNjU0bDIuNjAyLTEuNDk5OCAyLjYwNjkgMS40OTk4djIuOTk5NGwtMi41OTc0IDEuNDk5Ny0yLjYwNjctMS40OTk3WiIvPjwvc3ZnPg%3D%3D",
    "Oracle Cloud": "data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyBmaWxsPSIjZmZmIiByb2xlPSJpbWciIHZpZXdCb3g9IjAgMCAyNCAyNCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cGF0aCBkPSJNMTYuNDEyIDQuNDEyaC04LjgyYTcuNTg4IDcuNTg4IDAgMCAwLS4wMDggMTUuMTc2aDguODI4YTcuNTg4IDcuNTg4IDAgMCAwIDAtMTUuMTc2em0tLjE5MyAxMi41MDJINy43ODZhNC45MTUgNC45MTUgMCAwIDEgMC05LjgyOGg4LjQzM2E0LjkxNCA0LjkxNCAwIDEgMSAwIDkuODI4eiIvPjwvc3ZnPg%3D%3D",
}


def badge(key):
    label, color, logo, logo_color = CATALOG[key]
    if key in CUSTOM_LOGOS:
        logo = CUSTOM_LOGOS[key]
        logo_color = "white"
    return (
        f'<img src="https://img.shields.io/badge/{label}-{color}'
        f'?style=for-the-badge&logo={logo}&logoColor={logo_color}" '
        f'alt="{label.replace("%20", " ").replace("%23", "#")}" height="28" />'
    )


def category_of(key):
    if key in LANGUAGE_KEYS:
        return "languages"
    if key in AI_KEYS:
        return "ai"
    if key in DEVOPS_KEYS:
        return "devops"
    if key in DATABASE_KEYS:
        return "databases"
    return None


def collect_detected():
    """Zwraca zbiory technologii wykrytych w publicznych repozytoriach."""
    detected = {"languages": set(), "ai": set(), "devops": set(), "databases": set()}

    repos = []
    page = 1
    while True:
        chunk = api(f"/users/{OWNER}/repos?per_page=100&type=owner&page={page}")
        repos.extend(chunk)
        if len(chunk) < 100:
            break
        page += 1

    language_bytes = {}
    for repo in repos:
        if repo.get("fork") or repo.get("archived"):
            continue
        if repo["name"].lower() == OWNER.lower():
            continue  # pomijamy repozytorium profilu

        for topic in repo.get("topics") or []:
            key = TOPIC_MAP.get(topic.lower())
            if key:
                category = category_of(key)
                if category:
                    detected[category].add(key)

        try:
            langs = api(f"/repos/{repo['full_name']}/languages")
        except urllib.error.HTTPError:
            continue
        for name, size in langs.items():
            key = name if name in CATALOG else None
            if key and key in LANGUAGE_KEYS:
                language_bytes[key] = language_bytes.get(key, 0) + size

    total = sum(language_bytes.values())
    if total:
        for key, size in language_bytes.items():
            if size / total >= LANGUAGE_MIN_SHARE:
                detected["languages"].add(key)

    return detected


def merge(base, detected):
    """Bazowe pozycje w swojej kolejności, potem nowo wykryte (alfabetycznie)."""
    ordered = list(base)
    for key in sorted(detected):
        if key not in ordered:
            ordered.append(key)
    return ordered


def block(keys):
    if not keys:
        return "_Brak technologii._"
    return " ".join(badge(key) for key in keys)


def replace_section(text, name, content):
    pattern = re.compile(
        rf"(<!-- {name}:START -->)(.*?)(<!-- {name}:END -->)", re.DOTALL
    )
    if not pattern.search(text):
        raise SystemExit(f"Brak znaczników {name} w README.md")
    return pattern.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(3)}", text)


def main():
    detected = collect_detected()

    sections = {
        "LANGUAGES": merge(BASE_LANGUAGES, detected["languages"]),
        "AI": merge(BASE_AI, detected["ai"]),
        "DEVOPS": merge(BASE_DEVOPS, detected["devops"]),
        "DATABASES": merge(BASE_DATABASES, detected["databases"]),
    }

    with open(README, encoding="utf-8") as handle:
        text = handle.read()

    for name, keys in sections.items():
        text = replace_section(text, name, block(keys))

    with open(README, "w", encoding="utf-8") as handle:
        handle.write(text)

    for name, keys in sections.items():
        print(f"{name}: {', '.join(keys)}")


if __name__ == "__main__":
    main()
