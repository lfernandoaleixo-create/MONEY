#!/bin/bash
echo "=== INICIANDO SM1 v2 ==="
cd /home/ubuntu/projeto_trading/framework
python3 -u calibracao_sm1_v2_final.py 2>&1 | tee calibracao_sm1_v2_final.log
echo "=== SM1 CONCLUÍDA ==="
echo "=== INICIANDO SM3 v2 ==="
python3 -u calibracao_sm3_v2_final.py 2>&1 | tee calibracao_sm3_v2_final.log
echo "=== SM3 CONCLUÍDA ==="
echo "=== TUDO PRONTO ==="
