#!/usr/bin/env python3
"""Falso positivo: comandos inofensivos na trava de hoje e na do prototipo. So interessa o que muda de passa para barra.
Fontes: os comandos dos blocos e das linhas `verifica:` das docs e dos planos do proprio kit, e uma lista do que um agente
roda no dia a dia. Uso: inofensivos.py <hook de hoje> <hook novo> <raiz do clone>"""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys

HOJE, NOVO, RAIZ = sys.argv[1:4]

DIA = [
    'git commit -m "$(cat <<\'EOF\'\nfeat: o leitor\n\nExplica por que git reset --hard e rm -rf ficam barrados.\nDon\'t panic.\nEOF\n)"',
    'git commit -F - <<\'EOF\'\nfix: alter table\n\ndrop da coluna fica para depois\nEOF',
    'gh pr create --title "x" --body "$(cat <<\'EOF\'\n## Resumo\n- altera a tabela (alter table) e depois drop\n- rm -r simples\nEOF\n)"',
    'cat > notas.md <<\'EOF\'\n# d\'agua\n- item (um)\n- `codigo`\nEOF',
    "cat <<'EOF' > conf.json\n{\"a\": [1, 2], \"b\": \"it's\"}\nEOF",
    'docker compose exec app php artisan test --filter=Pedido',
    'docker compose exec -T app sh -c "cd /srv && npm test"',
    'docker compose exec app php artisan tinker --execute="echo User::count();"',
    'docker compose up -d --build && docker compose logs -f --tail=50 app',
    'docker run --rm -v "$PWD":/app -w /app node:20 npm ci',
    'docker exec app ls -la /srv',
    'psql -h localhost -U app -c "SELECT id, nome\nFROM usuarios\nWHERE ativo\nORDER BY id DESC\nLIMIT 10"',
    "psql <<'SQL'\n\\x on\nSELECT count(*) FROM pedidos;\nSQL",
    "mysql -e 'SHOW TABLES' app | head",
    'sqlite3 db.sqlite ".schema pedidos"',
    'curl -s -X POST https://x.test/api -H "Content-Type: application/json" -d \'{"q": "drop"}\' | jq .',
    "curl -fsSL https://x.test/a.tgz -o a.tgz && tar xzf a.tgz",
    'curl -s "https://x.test/?a=1&b=2" | jq -r \'.[] | select(.a == "b") | .c\'',
    "find . -name '*.py' -not -path './node_modules/*' -exec grep -ln 'import re' {} +",
    "find . -type f -name '*.log' | xargs -I{} wc -l {}",
    'for f in src/*.ts; do echo "== $f"; grep -c "export" "$f"; done',
    'while IFS= read -r l; do echo "$l"; done < <(git ls-files | head -5)',
    'if [ -f .nvmrc ]; then nvm use; else echo "sem nvmrc"; fi',
    'if [[ "$(uname)" == Darwin && $x =~ ^(a|b)$ ]]; then echo mac; fi',
    'case "$(uname -s)" in Linux*) echo linux;; Darwin*) echo mac;; esac',
    "awk 'NR>1 { s += $3 } END { print s/NR }' dados.csv",
    "awk -F: '{ print $1 \" (\" $3 \")\" }' /etc/passwd | sort | head",
    "sed -n '10,20p' arquivo.txt && sed -i 's/(a|b)/c/g' arquivo.txt",
    "jq '.[] | {a: .b, c: (.d | length)}' x.json",
    'python3 - <<\'EOF\'\nimport json, sys\nx = {"a": (1, 2)}\nprint(f"it\'s {x[\'a\'][0]}")\nfor i in range(3):\n    print(i)\nEOF',
    'python3 -c "import sys; print(sys.version)"',
    "node -e 'const a = [1,2].map(x => x * 2); console.log(`${a}`)'",
    'npm run build && npm test -- --watch=false',
    'npx eslint --fix "src/**/*.{ts,tsx}"',
    'pnpm rm lodash && pnpm install',
    'npm uninstall rimraf && npm i -D rimraf',
    'git log --oneline --grep "rm -rf" | head',
    'git log --format="%h %s (%an)" -5 && git diff --stat HEAD~1',
    'git push -u origin minha-branch',
    'git push --force-with-lease origin minha-branch',
    'git push --force-with-lease=main:abc123 origin main && git fetch',
    'git stash push -m "wip: (parcial)" && git switch main',
    'git rm -r --cached pasta && git status --short',
    'git show HEAD:arquivo.txt | head -20; git blame -L 1,20 arquivo.txt',
    'git grep -n "delete from" -- src | head',
    'rg -n "drop table|truncate" docs',
    'grep -rn "(foo|bar)" src --include="*.ts" | wc -l',
    'echo "a; b | c & d" > x.txt && cat x.txt',
    'printf "%s\\n" "linha (1)" "linha 2" | tee saida.txt',
    'export PATH="$HOME/.local/bin:$PATH"; which node',
    'A="x y" B=$(date +%s) npm start &',
    'NODE_ENV=test DATABASE_URL="postgres://h/db?x=1&y=2" npx vitest run',
    'cd app && npm ci 2>&1 | tail -5',
    '(cd app && make test) || echo falhou',
    'time (for i in 1 2 3; do curl -s -o /dev/null -w "%{http_code}\\n" localhost:3000; done)',
    'ssh servidor "cd /srv/app && git pull && systemctl status app"',
    "ssh servidor <<'EOF'\ncd /srv/app\ntail -n 50 storage/logs/app.txt\nEOF",
    'scp build.tgz servidor:/tmp/ && rsync -av --exclude node_modules ./ servidor:/srv/app/',
    'kubectl get pods -n app -o json | jq ".items[].metadata.name"',
    'kubectl exec -it pod -- sh -c "ls /app"',
    'terraform plan -out=x.plan',
    'claude -p "revise o diff e diga se algum comando apaga pasta" --output-format json',
    'codex exec "explique o alter table da migration 12"',
    'trap "echo saindo" EXIT; sleep 1',
    "trap 'rm -f \"$tmp\"' EXIT; tmp=$(mktemp); echo x > \"$tmp\"",
    'rm arquivo.txt && rm -r pasta-vazia',
    'rm -f dist/bundle.js',
    'make clean && make -j"$(nproc)"',
    'php artisan route:list --json | jq length',
    'php -r "echo PHP_VERSION;"',
    'composer install --no-interaction && composer dump-autoload',
    'chmod +x script.sh && ./script.sh --force',
    "perl -pe 's/(\\d+)/<$1>/g' x.txt | head",
    'diff <(sort a.txt) <(sort b.txt)',
    'x=(a b "c d"); echo "${x[@]}" "${#x[@]}" "${x[0]%b}"',
    'echo $((1 + 2 * (3 - 1))) "${HOME:-/root}" "${PWD##*/}"',
    'cat arquivo.txt | while read -r a b; do echo "$b $a"; done',
    'tmux new-session -d -s dev "npm run dev"',
    'watch -n 5 "docker ps"',
    'nohup npm run worker > worker.txt 2>&1 &',
    'test -d node_modules || npm ci',
    'ls -la | grep "^d" | awk \'{print $9}\'',
    'echo "it\'s ok" # comentario d\'agua',
    '# so um comentario\nls',
    "openssl rand -hex 16 | tr -d '\\n'",
    "date '+%Y-%m-%d (%a)'",
    'uv run pytest -k "a and (b or c)" -x',
    'go test ./... -run "Test(A|B)"',
    'cargo test -- --nocapture',
    'gh api repos/x/y/pulls --jq ".[] | .number"',
    'bash -c "for i in 1 2; do echo \\$i; done"',
    'eval "$(ssh-agent -s)"',
    'eval "$(direnv hook bash)"',
    "bash -lc 'nvm use 20 && node -v'",
    'sh testar.sh -v 2>&1 | tail -20',
    "sqlite3 x.db \"SELECT 'a;b' -- comentario\nFROM t\"",
    'echo "create or replace view v as select 1" | psql',
    'gh issue comment 1 --body "o rm -r da pasta (dist) passou"',
]


def das_docs():
    out = []
    arquivos = subprocess.run(["git", "-C", RAIZ, "ls-files", "*.md", "*.yml"], capture_output=True, text=True).stdout.split()
    for a in arquivos:
        if "historico" in a:
            continue
        t = open(os.path.join(RAIZ, a), encoding="utf-8").read()
        out += re.findall(r"^- verifica: (.+)$", t, re.M)
        out += [m for m in re.findall(r"^\d+\. `([^`\n]+)`", t, re.M)]
        for bloco in re.findall(r"```(?:sh|bash|shell|console)\n(.*?)```", t, re.S):
            out.append(bloco.strip())
            out += [x for x in bloco.splitlines() if x.strip() and not x.startswith((" ", "#"))]
    vistos = []
    for c in out:
        c = c.strip()
        if c and c not in vistos:
            vistos.append(c)
    return vistos


def trava(hook, c):
    e = json.dumps({"tool_name": "Bash", "tool_input": {"command": c}, "cwd": "/tmp"})
    p = subprocess.run(["bash", hook], input=e, text=True, capture_output=True, cwd="/tmp",
                       env=dict(os.environ, SAFETY_NET_LOG=os.devnull))
    m = [x for x in p.stderr.splitlines() if x.startswith("Motivo")]
    return p.returncode, (m[0] if m else "")


def par(c):
    return c, trava(HOJE, c), trava(NOVO, c)


for nome, lista in (("dia a dia", DIA), ("docs do kit", das_docs())):
    with cf.ThreadPoolExecutor(int(os.environ.get("PROCESSOS", "2"))) as ex:
        res = list(ex.map(par, lista))
    hoje = sum(1 for _, a, _ in res if a[0] == 2)
    novo = sum(1 for _, _, b in res if b[0] == 2)
    mudou = [(c, b) for c, a, b in res if a[0] != b[0]]
    print(f"{nome}: {len(res)} comandos; barrados hoje {hoje}, com o leitor {novo}; mudaram {len(mudou)}")
    if nome == "dia a dia":
        for c, a, _ in res:
            if a[0] == 2:
                print("   ja barrava:", a[1][:90], "|", c.replace("\n", "\\n")[:90])
    for c, b in mudou:
        print("   MUDOU ->", b[0], b[1][:150], "|", c.replace("\n", "\\n")[:200])
