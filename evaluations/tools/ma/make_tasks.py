"""Task list and leader prompt for each round. The written files hold absolute paths of this machine: do not publish them.
usage: python -I make_tasks.py <judging dir>
"""
import json
import os
import sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
root = os.path.abspath(sys.argv[1]).replace('\\', '/')
check = os.path.join(HERE, 'check_verdicts.py').replace('\\', '/')
man = json.load(open(root + '/manifest.json', encoding='utf-8'))
for rnd in range(1, man['rounds'] + 1):
    rows = [b['batch_id'] for b in man['batches'] if b['round'] == rnd]
    os.makedirs('%s/verdicts/round%d' % (root, rnd), exist_ok=True)
    tsv = '%s/round%d_tasks.tsv' % (root, rnd)
    with open(tsv, 'w', encoding='utf-8', newline='\n') as f:
        f.write('batch_id\tbatch_path\tverdict_path\n')
        for b in rows:
            f.write('%s\t%s/batches/round%d/%s.md\t%s/verdicts/round%d/%s.json\n' % (b, root, rnd, b, root, rnd, b))
    with open('%s/leader_round%d.txt' % (root, rnd), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'''너는 심사 {rnd}회차를 이끄는 세션이다. 직접 심사하지 않는다. 심사자를 띄우고, 판정 파일이 모두 생겼는지만 확인한다.

작업 목록: {tsv}
첫 줄은 제목이고, 그 아래 한 줄이 묶음 하나다. 탭으로 나뉜 세 칸은 묶음 번호, 묶음 파일의 경로, 판정 파일의 경로다. 모두 {len(rows)}묶음이다.

규칙
- 묶음 파일과 판정 파일의 내용을 읽지 않는다. 작업 목록과 아래 점검 명령의 출력만 본다.
- 다른 회차의 폴더를 열지 않는다. 웹 검색을 하지 않는다. 점검 명령 말고 다른 프로그램을 돌리거나 만들지 않는다.
- 심사자의 종류는 언제나 `ma-judge-s56`이다. 모델이나 다른 설정을 바꾸지 않는다. 이 종류를 띄울 수 없으면 다른 것으로 대신하지 말고 멈추고 알린다.
- 심사자에게는 아래 지시문의 경로만 채워 그대로 준다. 설명이나 의견을 보태지 않는다.

심사자에게 줄 지시문
묶음 파일: <묶음 파일의 경로>
판정 파일: <판정 파일의 경로>
묶음 파일 하나를 끝까지 읽고, 그 안의 지시대로 모든 항목을 판정해 판정 파일 하나를 쓴다.

순서
1. 작업 목록을 읽는다.
2. 점검 명령을 돌려 아직 판정이 없는 묶음을 확인한다. 새로 시작하면 모든 묶음이 나오고, 끊긴 뒤 이어서 하면 남은 묶음만 나온다.
   python -I "{check}" "{tsv}"
3. 남은 묶음을 목록 순서대로 열 개씩 띄운다. 심사자 하나가 묶음 하나를 맡는다. 열 개가 모두 끝날 때까지 기다린 뒤 다음 열 개를 띄운다. 모든 묶음을 한 번씩 낼 때까지 되풀이한다.
4. 점검 명령을 `--set-aside`를 붙여 한 번 돌린다. 파일이 없거나 JSON으로 읽히지 않는 묶음이 나오고, 읽히지 않는 파일은 이름이 바뀌어 따로 남는다.
   python -I "{check}" "{tsv}" --set-aside
5. 4에서 나온 묶음만 같은 지시문으로 한 번 더 낸다. 두 번 넘게 내지 않는다.
6. 점검 명령을 마지막으로 돌리고, 있는 판정 파일의 수와 끝내 없는 묶음의 번호를 한 번에 알리고 끝낸다.
''')
    print('round', rnd, len(rows), 'batches')
