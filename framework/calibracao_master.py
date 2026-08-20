"""
Script Master de Calibração — Roda SM1, SM2, SM3, SM4 em sequência.
Conforme Documento de Métrica Master v2.0.
Projetado para rodar em background com nohup.
"""
import subprocess
import sys
import time
from pathlib import Path

SCRIPTS = [
    'calibracao_sm1_6meses.py',
    'calibracao_sm2_6meses.py',
    'calibracao_sm3_6meses.py',
    'calibracao_sm4_6meses.py',
]

FRAMEWORK_DIR = Path('/home/ubuntu/projeto_trading/framework')
LOG_DIR = Path('/home/ubuntu/projeto_trading/framework/calibracao_resultados_6meses')
LOG_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("CALIBRAÇÃO MASTER — TODAS AS ESTRATÉGIAS")
print("=" * 70)
print(f"Scripts: {len(SCRIPTS)}")
print()

total_start = time.time()

for script in SCRIPTS:
    script_path = FRAMEWORK_DIR / script
    log_name = script.replace('.py', '_LOG.txt').upper()
    log_path = LOG_DIR / log_name
    
    print(f"\n{'='*70}")
    print(f"INICIANDO: {script}")
    print(f"Log: {log_path}")
    print(f"{'='*70}")
    
    t0 = time.time()
    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(FRAMEWORK_DIR),
        capture_output=True,
        text=True,
    )
    t1 = time.time()
    
    # Salvar output no log
    with open(log_path, 'w') as f:
        f.write(result.stdout)
        if result.stderr:
            f.write("\n\n=== STDERR ===\n")
            f.write(result.stderr)
    
    if result.returncode == 0:
        print(f"  ✅ CONCLUÍDO em {(t1-t0)/60:.1f} min")
    else:
        print(f"  ❌ ERRO (returncode={result.returncode}) em {(t1-t0)/60:.1f} min")
        print(f"  Últimas linhas do stderr:")
        for line in (result.stderr or '').strip().split('\n')[-5:]:
            print(f"    {line}")

total_elapsed = time.time() - total_start
print(f"\n{'='*70}")
print(f"CALIBRAÇÃO MASTER CONCLUÍDA — Tempo total: {total_elapsed/60:.1f} min")
print(f"{'='*70}")
