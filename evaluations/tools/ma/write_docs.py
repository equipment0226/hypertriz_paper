"""Write INVENTORY.md and PROTOCOL.md from the tables, so that no number is typed by hand.
usage: python -I write_docs.py <evidence repo> <eval/ma dir> [<effect name check csv>]
The effect-name check needs a listing that is not public; only its total is written, and the sentence is left out without the file.
"""
import csv
import json
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C

repo, root = sys.argv[1], sys.argv[2]


def load(*p):
    with open(os.path.join(root, *p), encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def table(rows, cols):
    return '\n'.join(['| ' + ' | '.join(h for _, h in cols) + ' |', '|' + ' --- |' * len(cols)] + ['| ' + ' | '.join(str(r[c]) for c, _ in cols) + ' |' for r in rows])


inv = load('tables', 'inventory_counts.csv')
R = {k: int(v) for k, v in next(r for r in inv if r['question'] == 'regular 20').items() if k != 'question'}
A = {k: int(v) for k, v in next(r for r in inv if r['question'] == 'all 21').items() if k != 'question'}
order = load('tables', 'order_check.csv')
eff = ''
if len(sys.argv) > 3:
    with open(sys.argv[3], encoding='utf-8-sig') as f:
        e = next(r for r in csv.DictReader(f) if r['question'] == 'regular 20')
    eff = ' 목록을 가진 쪽에서 이름을 한 번 대조한 결과, 정규 20문항의 효과 %s개 가운데 %s%%의 이름이 목록(이름과 별칭)에 그대로 있었다. 시스템은 목록 밖의 효과도 허용하고 이름을 고쳐 적기도 하므로, 나머지가 모두 지어낸 것이라는 뜻은 아니다. 항목별 대조 결과는 공개하지 않고 분석에도 쓰지 않는다.' % (e['effects'], e['share_pct'])
samp = load('sample', 'sampling_table.csv')
man = json.load(open(os.path.join(root, 'judging', 'manifest.json'), encoding='utf-8'))
o = lambda sel, k: sum(float(r[k]) for r in order if sel(r['question']))
reg, exc = (lambda q: q != C.EXCEPTION), (lambda q: q == C.EXCEPTION)
providers = sorted({x for q in json.load(open(os.path.join(root, 'contexts.json'), encoding='utf-8')) for x in json.load(open(os.path.join(repo, q, 'logs', 'late_stage_summary.json'), encoding='utf-8'))['api_provider_logged']})
comma = lambda n: format(n, ',')
visible = R['final_solutions'] + R['other_versions'] + R['also_covers']
Q = ('question', '문항')

text = f'''# 저장된 21건에서 잴 수 있는 것과 없는 것

정규 20문항과 Q-018의 리포트(`Q-NNN_totalreport.html`), 결과 표(`Q-NNN_ideas.xlsx`), `logs/`, `total evalset.xlsx`를 읽어 셌다. 표의 수는 모두 `extract_reports.py`가 만든 `inventory_counts.csv`에서 왔다. Q-018은 논문 본문에서 처음부터 끝까지 따라가 보이는 예로 쓰므로, 언제나 따로 세고 정규 20문항과 합쳐 결과를 내지 않는다.

## 한눈에

| 평가 | 그대로 잴 수 있는 것 | 저장된 기록에 없어 잴 수 없는 것 | 대신 재는 것 |
| --- | --- | --- | --- |
| MA-01 | 나눈 문제의 충실성, 서로 다름, 경로 | 문제마다 적힌 역할, 제약 등 재정의 단계의 나머지 칸 | 없음 |
| MA-02 | 범위 이름과 층위의 타당성 | 자원 목록, 깊이, 부모 연결, 범위가 인용한 자원, 범위의 정의와 작용 자리 | 조건 A 실행의 단계 기록에서 따로 잰다 |
| MA-03 | 없음(국소 문제와 IFR의 글이 없다) | 국소 문제와 IFR의 원문, 근거로 든 자원 작용 | 해법이 스스로 적은 모순과 이상 상태로 견준 대리 측정. 원문은 조건 A 실행에서 잰다 |
| MA-04 | 묶음 안의 다른 버전이 대표와 같은 해법인가, 남은 중복 | 병합 전 원안의 글, 묶음 전체 명단, 병합에서 빠진 것(재현율) | 남은 중복 쌍의 비율 |
| MA-05 | 사례와 효과가 해법에 맞는가 | 효과의 데이터베이스 번호, 데이터베이스 목록, 사례의 출처 | 없음 |
| MA-06 | 골라낸 해법의 정밀도, 리포트에 놓인 순서와 유용성 | 검토 점수(0~5)의 값 | 리포트 순서, 그리고 순서에서 추정한 등급 |

## MA-01 문제 재정의

- 자료: 리포트 머리의 `Objective`, `Problem` 목록, `Conditions to Keep`, 문제 카드의 분야 표시.
- 정규 20문항에 문제 {R['problems_listed']}개(공학 {R['problems_eng']}, 경영 {R['problems_biz']}, 리포트에 경로 표시가 없는 것 {R['problems_not_solved']}), 같은 문항 안의 쌍 {R['problem_pairs']}개. 21건으로는 {A['problems_listed']}개와 {A['problem_pairs']}쌍이다.
- 표시가 없는 {R['problems_not_solved']}개는 목록에는 있으나 "따로 풀지 않음"으로 적힌 문제다. 이 가운데 {R['lane_from_log']}개는 로그의 분야별 분석 호출 수에서 경로를 알아냈다(문항마다 하나뿐이고 한쪽 분야의 호출이 카드보다 하나 많을 때만).
- 경영 경로는 정규 실행의 네 문항에만 있어 경로별 정확도의 구간이 넓다.

{table(inv, [Q, ('problems_listed', '문제'), ('problems_eng', '공학'), ('problems_biz', '경영'), ('problems_not_solved', '풀지 않음'), ('lane_from_log', '로그로 안 경로'), ('problem_pairs', '문제 쌍')])}

## MA-02 자원 2단계와 범위

- **자원은 한 건도 남아 있지 않다.** 리포트에는 자원 목록도, 깊이도, 부모도, 범위별 인용 자원도 없다. 해법 글에 `R12` 같은 번호가 드문드문 남아 있을 뿐이고 이름을 되찾을 수 없다. 그래서 깊이별 실재성, 부모 연결, 범위-자원 대응은 21건으로 잴 수 없다.
- 남은 것은 범위의 층위와 이름이다. 로그에는 범위가 {comma(R['scopes_analysed_log'])}개 분석됐고, 그 가운데 최종 해법의 대표 아이디어가 나온 {R['scopes_visible']}개만 이름이 보인다(정규 20문항). 보이는 범위는 해법을 낸 범위라서 전체보다 좋게 나올 수 있다.
- 대상(target)이 적혀 있지 않아 층위 판정은 보조 지표로만 쓴다. 심사자에게는 시스템이 정한 층위를 보이지 않는다.
- 대조 실험의 조건 A 실행은 단계별 답을 남긴다. `extract_stage_records.py`로 자원, 부모 사슬, 범위 정의, 인용 자원, 국소 문제의 원문을 뽑는다. 운영 실행과 경로도 깊이 설정도 다르므로(MCP 경로의 표준 깊이) 별도 층으로 재고, 21건의 값과 합치지 않는다.

{table(inv, [Q, ('scopes_analysed_log', '분석한 범위(로그)'), ('scopes_visible', '이름이 보이는 범위'), ('scope_SUPER', 'SUPER'), ('scope_TARGET', 'TARGET'), ('scope_SUB', 'SUB')])}

## MA-03 추가 국소 문제와 IFR

- **국소 문제와 IFR의 글은 없다.** 로그에는 개수만 있다(정규: 원래 쌍을 합해 {comma(R['local_rows_log'])}줄, 범위마다 평균 {R['local_rows_log'] / R['scopes_analysed_log']:.2f}줄). 해법의 번호와 카드의 표시(`IFR2` 등)로 어느 국소 문제에서 왔는지는 안다.
- 대리 자료: 해법마다 적힌 `Contradiction It Solves`의 첫 문단과 `Distance from the Ideal Result`. 해법을 연구한 뒤에 다시 쓴 글이라 국소 문제의 원문이 아니다.
- 출처가 한 갈래로 분명한 해법만 쓴다. 번호와 표시를 맞추어 보면 표시 없음은 원래 쌍에서만, `IFRk`는 추가 국소 문제 하나가 섞인 것, "spanning"은 여러 국소 문제가 합쳐진 것으로 읽힌다(번호가 `IFRk`인데 표시가 다른 k인 경우는 없었다). 이 읽기는 기록에서 추정한 것이다.
- 정규 20문항: 원래 쌍 {R['traces_original']}개, 추가 국소 문제 {R['traces_additional']}개, 같은 범위의 (추가, 원래) 짝 {R['trace_pairs']}개.
- **대조 짝 {R['trace_pairs_control']}개**: 같은 국소 문제에서 나온 두 해법의 글이다. 해법이 다르면 글도 달라지므로, (추가, 원래) 짝의 "서로 다름" 비율은 이 대조 짝의 비율과 견주어야 뜻이 있다.

{table(inv, [Q, ('local_rows_log', '국소 문제(로그)'), ('traces_original', '원래 쌍의 글'), ('traces_additional', '추가 문제의 글'), ('trace_pairs', '추가-원래 짝'), ('trace_pairs_control', '대조 짝'), ('branch_several', '여러 갈래가 합쳐진 해법')])}

## MA-04 계층적 병합

- 원안은 {comma(R['raw_ideas'])}개였다는 수만 남아 있고 글은 없다. 최종 해법 {comma(R['final_solutions'])}개, 그 아래 "다른 버전" {comma(R['other_versions'])}개({comma(R['solutions_with_versions'])}개 해법), "함께 담은 것"(`Also Covers`) {comma(R['also_covers'])}개를 모두 합해도 {comma(visible)}개로, 원안 수의 {100 * visible / R['raw_ideas']:.0f}%다. 나머지가 어느 묶음에 들어갔는지는 알 수 없다.
- 그래서 재현율은 잴 수 없고, 글이 남은 묶음 구성원의 정밀도와 최종 해법 사이에 남은 중복만 잰다.
- "다른 버전"은 대표와 구성이 다른 것만 추려 적은 목록이다. 글자까지 같은 원안은 목록에 나타나지 않으므로, 이 정밀도는 병합 전체의 정밀도보다 낮게 나올 수 있다.
- `Also Covers`는 실행안에 부분으로 담긴 안이다. 같은 해법이 아니라 겹침(1 이상)으로 읽는다. 묶음 크기도 보이는 구성원의 수다.
- 남은 중복: 해법마다 글자 두 개 단위 TF-IDF 코사인이 가장 큰 이웃을 짝지어 {comma(R['neighbour_pairs'])}쌍을 얻었다. 가장 가까운 이웃만 보므로 중복의 하한이다. 무작위 쌍을 문항마다 3개씩(Q-018은 60개) 섞어 심사자가 아무 쌍이나 같다고 하지 않는지 본다.

{table(inv, [Q, ('raw_ideas', '원안(수만)'), ('final_solutions', '최종 해법'), ('solutions_with_versions', '다른 버전이 있는 해법'), ('other_versions', '다른 버전'), ('also_covers', '함께 담은 것'), ('neighbour_pairs', '가까운 이웃 쌍')])}

## MA-05 다른 분야 사례와 효과

- 정규 20문항: 사례 {comma(R['cases'])}개({comma(R['solutions_with_cases'])}개 해법), 효과 {comma(R['effects'])}개({comma(R['solutions_with_effects'])}개 해법).
- **사례 {comma(A['cases'])}개 모두에 "출처를 찾아보지 않은 일반 지식"이라는 표시가 붙어 있다**(21건 {comma(A['cases_marked_general_knowledge'])}개). 사례가 실재하는지는 이 기록으로 확인할 수 없어 기준에 넣지 않았다. 표시는 모든 항목에 같으므로 심사자에게 보이지 않게 지웠다.
- 같은 산업의 사례가 "다른 분야"로 붙은 것이 눈에 띄어 `cross_field` 기준을 더했다. 해법의 설계 내용을 효과처럼 적은 것이 있어 `is_effect` 기준을 더했다.
- 효과의 데이터베이스 번호와 목록은 저장된 기록에 없다. 리포트에는 이름과 원리만 있다.{eff}

{table(inv, [Q, ('solutions_with_cases', '사례가 있는 해법'), ('cases', '사례'), ('solutions_with_effects', '효과가 있는 해법'), ('effects', '효과')])}

## MA-06 상위 해법 선별

- 골라낸 해법: `Q-NNN_ideas.xlsx`의 채택 순위(정규 {R['key_picks']}개, 문항마다 1~5개)와 리포트 첫머리에 실린 해법(핵심, 특허 방향, 실현 가치가 높은 안을 합해 {R['front_page']}개).
- **검토 점수는 남아 있지 않다.** 리포트의 `Review Result`는 글뿐이다.
- 리포트의 카드 순서는 핵심 해법, 검토 평균 점수, 병합 순번 순으로 정해지는 것으로 보인다. 정규 20문항에서 카드 이웃 {o(reg, 'adjacent_pairs'):.0f}쌍 가운데 병합 순번이 거꾸로 가는 곳은 {o(reg, 'descents'):.0f}곳으로, 무작위라면 기대되는 {o(reg, 'descents_expected_if_random'):.0f}곳보다 훨씬 적다. 점수가 같은 안끼리 순번대로 늘어섰다는 읽기와 맞는다. Q-018은 {o(exc, 'adjacent_pairs'):.0f}쌍 가운데 {o(exc, 'descents'):.0f}곳(기대 {o(exc, 'descents_expected_if_random'):.0f}곳)이라 이 읽기가 약하다.
- 그래서 순위 지표는 둘이다. (1) 리포트에 놓인 자리. 독자가 실제로 보는 순서다. (2) 순번이 거꾸로 가는 곳마다 한 등급 내려갔다고 본 추정 등급. 같은 범위의 카드가 한데 묶이면서 앞으로 당겨진 안은 등급을 비운다(정규 {comma(R['tier_known'])}개에 등급이 있다). 순서는 한 문제 카드 안에서만 뜻이 있으므로 비교도 그 안에서 한다.
- `Q-NNN_ideas_evaluation.xlsx`의 이전 판정은 사람 해법과의 대응을 본 것이고 이 평가에 쓰지 않는다.

{table(inv, [Q, ('final_solutions', '최종 해법'), ('key_picks', '채택'), ('front_page', '첫머리에 실림'), ('tier_known', '추정 등급이 있는 해법')])}
'''
with open(os.path.join(root, 'INVENTORY.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(text)

KIND = {'frame': '문항 정리', 'problem': '문제', 'problem_pair': '문제 쌍', 'scope_label': '범위 이름', 'original': '원래 쌍의 글', 'additional': '추가 국소 문제의 글',
        'additional_vs_original': '추가-원래 짝', 'same_row_control': '같은 국소 문제의 대조 짝', 'other_version': '다른 버전-대표', 'also_covers': '함께 담은 것-대표',
        'nearest_neighbour': '가까운 이웃 쌍', 'random_control': '무작위 대조 쌍', 'case': '다른 분야 사례', 'effect': '효과', 'key_pick': '채택한 해법', 'not_picked': '채택하지 않은 해법'}
rows = [{**s, 'name': KIND[s['kind']]} for s in samp]
SC = [('module', '평가'), ('name', '항목'), ('frame', '전체'), ('n', '표본'), ('min_per_question', '문항당 최소(있는 문항)'), ('max_per_question', '문항당 최대'),
      ('half_width_pp_p50', '반폭(50%일 때)'), ('half_width_pp_p80', '반폭(80%일 때)'), ('half_width_pp_p90', '반폭(90%일 때)')]
b = man['batches_per_round']['1']
plan = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sampling_plan.json'), encoding='utf-8'))['stage']
proto = f'''# 모듈별 정확도 평가(MA-01 ~ MA-06) 계획서

이 파일, 표본, `manifest.json`, 지시문, 스크립트를 첫 판정보다 먼저 커밋한다. 커밋한 뒤에는 고치지 않고, 달라진 점은 `evaluations/DEVIATIONS.md`에 적는다. 이 계획서를 쓸 때까지 실제 판정은 한 건도 하지 않았다. 자체 점검에 쓴 판정은 난수로 만든 합성값이다.

## 1. 무엇을 재는가

이 워크플로에만 있는 단계가 낸 것이 맞는지를 단계별로 잰다. 대상은 세 층이고, 층끼리 합쳐 비율을 내지 않는다.

1. **정규 20문항**: 이미 끝난 운영 실행의 저장된 기록. 주 결과다.
2. **Q-018**: 논문 본문에서 따라가 보이는 예. 같은 표를 이 실행만으로 따로 내어 나란히 싣는다. MA-06은 하지 않는다.
3. **MCP 경로의 표준 깊이 실행(조건 A)**: 대조 실험의 조건 A 여섯 실행. 운영 기록에 없는 자원과 국소 문제의 원문만 여기서 잰다. 여섯 실행이 모두 끝난 뒤에 판정한다. 운영 실행의 값으로 읽지 않는다.

기록에 무엇이 있고 없는지는 `INVENTORY.md`에 있다.

| 평가 | 주 지표(1차) | 보조 지표 |
| --- | --- | --- |
| MA-01 | 문제의 충실성, 문제 쌍이 서로 다른 비율, 경로가 심사자와 같은 비율 | 목표와 고정 조건의 보존, 빠뜨린 문제 |
| MA-02 | 범위가 한 덩어리로 짚히고 문제와 이어지는 비율 | 심사자가 시스템의 층위를 모른 채 고른 층위와의 대조표 |
| MA-03 | (추가, 원래) 짝이 서로 다른 비율에서 대조 짝의 비율을 뺀 값 | 추가 국소 문제의 근거, 이상 상태와의 짝맞음, 원래 쌍과의 비교 |
| MA-04 | 과병합: 다른 버전으로 합친 안이 다른 해법(0)인 비율. 남은 중복: 따로 둔 가까운 이웃이 같은 해법(2)인 비율 | 대조표 전체, 겹침(1)을 반대쪽으로 센 민감도, 함께 담은 것, 묶음 크기별 값 |
| MA-05 | 사례와 효과가 관련 있고 맞게 쓰인 비율 | 정말 다른 분야인가, 일반 효과인가, 원리가 맞게 적혔는가 |
| MA-06 | 채택 해법의 정밀도와 채택하지 않은 해법의 정밀도의 차이, 리포트 순서의 AUC | 첫째 해법의 정밀도, 첫머리에 실린 해법, 추정 등급의 AUC, 순위 상관 |

MA-04의 대조표는 행이 시스템의 결정(다른 버전으로 합침, 따로 둔 가까운 이웃, 무작위 대조 쌍)이고 열이 심사자의 판정(같은 해법, 겹침, 다른 해법)이다.

## 2. 판정 전에 고정하는 것

- 심사 모델: `claude-sonnet-5-6`. 실행 기록에 남은 모델 ID를 확인한다. 다른 모델이 답한 묶음은 버리고 다시 낸다.
- 묶음 하나를 새 심사자(하위 에이전트) 하나가 맡는다. 심사자는 묶음 파일 하나만 읽고 판정 파일 하나만 쓴다. 도구는 파일 읽기와 쓰기뿐이고 웹 검색은 없다. 묶음 파일에 지시문, 기준, 문제의 원문, 항목이 모두 들어 있다.
- 회차마다 이끄는 세션 하나가 심사자를 열씩 띄운다. 이끄는 세션은 묶음과 판정의 내용을 읽지 않고, 판정 파일이 있는지와 JSON으로 읽히는지만 점검 프로그램으로 확인한다.
- 시스템의 결정은 묶음에 없다. 합친 쌍인지 따로 둔 쌍인지, 대조 짝인지, 채택했는지, 어느 층위와 경로로 정했는지를 보이지 않는다.
- 회차: 서로 독립인 3회. 같은 항목을 회차마다 다른 시드 순서, 다른 묶음, 다른 이름표로 낸다. 한 묶음은 {man['max_items']}개 이하이고 항목 글은 {comma(man['max_item_chars'])}자 안팎까지다.
- 시드: {man['seed']}. 표본, 순서, 이름표, 부트스트랩이 모두 이 시드에서 나온다.
- 표본: {comma(man['items'])}개 항목. 회차마다 묶음 {sum(b.values())}개({', '.join('%s %d' % x for x in b.items())}), 세 회차에 {len(man['batches'])}개.
- 표본 파일의 SHA-256: `{man['sample_sha256']}`. 항목의 번호는 `sample_ids.csv`에 있다.

지시문은 파일의 SHA-256으로 정한다(줄바꿈은 LF로 맞추어 계산).

{table([{'f': k, 'h': '`%s`' % v} for k, v in man['prompts_sha256'].items()], [('f', '지시문'), ('h', 'SHA-256')])}

묶음마다의 해시와 스크립트의 해시는 `manifest.json`에 있다. 묶음 파일은 저장소에 두지 않는다. 스크립트로 다시 만들면 같은 해시가 나온다.

## 3. 표본 크기

문항마다 같은 수를 뽑고, 모자라는 문항의 몫은 다른 문항에 나눈다. 문항 안에서는 시드로 무작위로 뽑는다. 항목이 적은 것은 모두 본다. 반폭은 95% Wilson 구간 너비의 절반(퍼센트포인트)이다. 비율이 80%라면 표본 400개의 반폭은 3.9, 300개는 4.5다. 400개에서 800개로 늘려도 1.1포인트쯤 좁아질 뿐이고, 실제 불확실성은 문항이 20개뿐이라는 데서 더 크게 온다.

MA-06은 채택한 해법 60개를 모두 보고, 나머지 최종 해법에서 340개를 뽑는다.

정규 20문항:

{table([r for r in rows if r['group'] == 'regular'], SC)}

Q-018(묶음에는 정규 문항과 섞어 넣고 집계만 따로 한다):

{table([r for r in rows if r['group'] == 'exception' and int(r['n'])], [SC[0], SC[1], SC[2], SC[3], SC[7]])}

조건 A 실행은 여섯 실행이 끝난 뒤 따로 뽑는다. 목표는 자원 깊이 0/1/2에서 {plan['depth_0']}/{plan['depth_1']}/{plan['depth_2']}개(모자라면 전부), 범위-자원 연결 {plan['scope_link']}개, 범위와 국소 문제는 전부다. 지시문은 위의 MA-02, MA-03 파일을 그대로 쓴다. 표본을 뽑은 뒤 판정 전에 그 표본의 manifest를 커밋한다.

## 4. 읽을 수 없는 답과 동률

- 판정 파일이 없거나 JSON으로 읽히지 않거나 묶음 번호가 다르면 같은 묶음을 새 심사자에게 한 번 다시 낸다. 그래도 안 되면 그 회차의 표는 없는 것으로 친다. 읽히지 않은 첫 답도 지우지 않고 남긴다.
- 빠진 항목, 두 번 적힌 항목, 정하지 않은 값은 그 회차의 표가 없는 것으로 친다. 좋은 값으로 고쳐 읽지 않는다. 판정 내용을 보고 다시 내는 일은 하지 않는다.
- 세 표면 다수결이다. 세 단계 척도에서 셋이 모두 다르면 가운데 값으로 한다. 경로(`lane`)와 층위(`level`)에서 셋이 모두 다르면 결과 없음이다.
- 두 표만 있고 서로 다르면 낮은 값으로 하고 표시한다(경로와 층위는 결과 없음). 한 표 이하면 결과 없음으로 빼고 그 수를 표에 적는다.

## 5. 분석

- 항목을 모은 비율과 95% Wilson 구간, 문항을 10,000번 다시 뽑은 95% 부트스트랩 구간, 문항별 비율, 모집단 가중 비율을 함께 낸다. 한 문항 안의 항목은 서로 닮아 Wilson 구간은 실제보다 좁다. 정규 20문항의 본문에는 부트스트랩 구간을 함께 적는다. Q-018은 문항이 하나라 Wilson 구간만 낸다.
- 나누어 보는 기준: 원래 쌍과 추가 국소 문제, 보이는 묶음 크기, 공학과 경영, 범위 층위, 자원의 깊이. 나눈 값은 탐색으로 읽고 가설 검정을 하지 않는다.
- MA-06의 유용은 `G = 1`, `C = 1`, `M = 2`다(대조 실험과 같은 정의). 정밀도는 채택한 k개(문항마다 1~5개) 가운데 유용한 비율이고, 같은 수를 무작위로 골랐을 때의 기댓값을 옆에 적는다. 채택하지 않은 해법은 표본이므로, 모든 해법을 아우르는 값과 순서 지표는 표본 하나가 대신하는 해법 수(문항의 전체 수 ÷ 표본 수)로 가중한다. AUC는 같은 문제 카드 안의 (유용, 유용하지 않음) 짝에서 유용한 쪽이 앞에 놓인 비율이다. 0.5면 순서에 정보가 없다.
- 심사의 신뢰도는 기준마다 세 표가 모두 같은 비율, 짝 일치율, Fleiss의 카파로 내고 층마다 따로 계산한다. **카파가 0.6보다 낮은 기준은 그 기준을 쓰는 모든 표에 "낮은 일치"로 표시한다**(CSV의 `low_agreement`, LaTeX의 †). 모든 표가 한 값이면 카파를 계산할 수 없고, 그렇게 적는다. 한 값이 대부분이면 카파는 낮게 나오므로 일치율과 함께 읽는다.
- 표는 CSV와 LaTeX의 `array`로 낸다. 정규 20문항과 Q-018을 다른 파일로 둔다. 칸을 비운 배치는 `tables/layout/`에 미리 만들어 두었다.
- 합격선은 정하지 않는다. 결과가 낮아도 항목이나 기준을 바꾸어 다시 재지 않는다.
- 사람 판정: 정규 20문항의 표본에서 모듈마다 30개를 시드로 뽑아 빈 판정표를 만들어 두었다. 시스템의 결정과 심사 모델의 판정은 적지 않았다. 첫 결과에는 들어가지 않고, 채워지면 심사 모델과의 일치를 따로 보고한다.

## 6. 수가 뜻하는 것과 뜻하지 않는 것

- 심사 모델은 시스템이 쓴 모델과 **같은 회사의 모델**이다. 같은 자료에서 배운 잘못을 함께 옳다고 볼 수 있어 값이 높게 나올 수 있다. 세 회차도 같은 모델이므로 회차끼리의 일치는 정확하다는 증거가 아니다. 사람이 판정한 표본과 견주기 전에는 모두 예비 결과다.
- 심사자는 묶음 말고도 실행 환경이 모든 하위 에이전트에 붙이는 안내를 함께 받는다. 그 안내에서 연구의 주제를 짐작할 수 있다. 시스템의 결정은 거기에 없지만, 환경까지 완전히 가린 심사는 아니다.
- 정규 20건의 모델명은 받은 로그에 남아 있지 않다. 같은 회사라는 것은 로그의 공급자 기록(21건 모두 {', '.join(providers)})에서 온다.
- "실제로 있다", "원리가 맞다"는 웹 검색 없이 내린 **개연성 판단**이다. 현장에 그 자원이 있다거나 사례가 실재한다는 확인이 아니다.
- MA-02의 21건 값은 범위 이름의 타당성이지 자원의 정확도가 아니다. 해법을 낸 범위만 보인다.
- MA-03의 21건 값은 연구를 마친 해법이 다시 적은 글을 견준 대리 측정이다. 대조 짝과의 차이로만 읽는다.
- MA-04의 과병합은 글이 남은 구성원만의 값이다. 남은 중복은 가장 가까운 이웃만 본 값이라 모든 쌍의 중복률이 아니다. 병합의 재현율은 잴 수 없다.
- MA-05는 사례가 실재하는지 재지 않는다.
- MA-06의 순서는 리포트에 놓인 자리이고 검토 점수가 아니다. 추정 등급은 순서의 규칙성에서 거꾸로 읽은 값이다. 채택 해법이 문항마다 3개 안팎이라 정밀도의 구간이 넓다.
- Q-018의 값은 실행 하나의 값이다. 다른 질문으로 넓혀 읽지 않는다.
- 비율은 시스템이 낸 것 가운데 맞는 것의 비율(정밀도)이다. 시스템이 놓친 것은 재지 않는다. MA-01의 `coverage`만 예외다.

## 7. 남기는 기록

심사자가 쓴 판정 파일(읽히지 않아 따로 둔 것 포함), 이름표 대응표, 심사 모델 ID와 시각, 다수결 결과, 일치도, 분석 표. 프로그램은 `evaluations/tools/ma/README.md`의 순서대로 다시 돌릴 수 있다.
'''
with open(os.path.join(root, 'PROTOCOL.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(proto)
print('written')
