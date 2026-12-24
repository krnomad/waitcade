from ink import BLACK, PEARL, JADE, GOLD, RED, FOG, mix
from road import ACTIONS, ARTS, CHAPTERS, TOTAL, TIPS

VIOLET = 0xcb98ff
BLUE = 0x76bbff
ORANGE = 0xff953b
PINK = 0xff83c9


def cue(g):
    s = g.state
    n = f'{g.beat+1}/{len(g.pattern)}'
    if g.lock and s in ('flash','rush','break','seal','wind','link'):
        return '너무 빨라요   /   자세 회복 중', RED
    if s=='wind':
        if g.placed:
            foot = '발판 성공'
        elif g.required:
            foot = g.arrow.upper()+' 한 발 필수'
        else:
            foot = g.arrow.upper()+(' 한 발로 집중 +1' if g.focus<3 else ' 한 발로 선공 유도')
        return (foot+'   /   '+g.style+' · '+ACTIONS[g.action][0],
                JADE if g.placed else BLUE if g.required else PEARL)
    if s=='chase':
        return ('물러섰다   /   X 추격 후 J   또는   F 일섬' if g.can_special else
                '물러섰다   /   지금 X 추격 후 J 반격'), JADE
    if s=='miss' and g.chapter:
        return '빈틈을 놓쳤습니다   /   멀면 X 추격 후 J', FOG
    if s=='fake':
        return '허초   /   누르지 마세요', VIOLET
    if s=='turn':
        return f'지금 {g.arrow.upper()}   협공 방향 전환   {n}', BLUE
    if s=='rush':
        return f'지금 X   돌진 통과   {n}', RED
    if s=='seal':
        return f'지금 F   봉인 끊기   {n}', PINK
    if s=='break':
        return f'지금 J   방패 깨기   {n}', ORANGE
    if s=='link':
        return '다음 수   /   '+ACTIONS[g.pattern[g.beat]][0], JADE
    if s=='open' and g.can_special:
        return 'F   일섬  /  두 칸 베기      J  반격', RED


def board(c,game):
    n = game.next
    y = c.h//4
    c.wash(lambda col:mix(col,BLACK,.45))
    c.box(3,2*y-18,c.w-6,37,BLACK)
    color = GOLD if n==TOTAL else JADE
    c.box(4,2*y-18,c.w-8,1,color)
    c.box(4,2*y+18,c.w-8,1,color)
    c.center(y-8,'  검 객 여 정    /    '+str(n)+' · 40 승  ',BLACK,color)
    for i in range(40):
        c.box(c.w//2-23+i+i//5,2*y-13,1,1,JADE if i<n else GOLD if i==n else 0x374154)
    if n==TOTAL:
        c.center(y-4,'종 장    /    칼집을 잇다',GOLD)
        c.center(y-1,'두 조각이 맞물리자 스승은 검을 거두었다.',PEARL)
        c.center(y+1,'“이제 네가 길을 지나는 이들의 첫 상대가 되어라.”',PEARL)
        c.center(y+3,'새벽의 대숲에 첫 제자가 찾아왔다.',JADE)
        c.center(y+6,'여덟 문파 제패    /    무명검 계승',GOLD)
        c.center(y+8,'M  타이틀    Q  종료',FOG)
    else:
        ch,r = divmod(n,5)
        place,school,story,fights = CHAPTERS[ch]
        name,style = fights[r][:2]
        c.center(y-5,f'제{ch+1}장  {place}  /  {school}    {r+1}·5    {name}  [{style}]',GOLD)
        c.center(y-3,story,PEARL)
        c.center(y-1,TIPS[ch],JADE)
        reward = '무명검 계승' if ch==7 else ARTS[ch][0]+' 해금'
        earned = ARTS[ch-1][0]+' 습득    /    ' if ch and not r else ''
        c.center(y+1,f'{earned}앞으로 {5-r}승   /   {reward}',GOLD)
        if ch:
            art,info = ARTS[game.art]
            c.center(y+3,f'A <   장착 {game.art+1}/{ch}   {art} · {info}   > D',PEARL)
        else:
            c.center(y+3,'금빛마다 SPACE   /   집중 세 칸이면 반격 대신 F 일섬',PEARL)
        hint = ('흰 점선은 선택   /   이동 키는 짧게 한 번' if not ch else
                '상대가 물러나면 X로 추격한 뒤 J   /   집중이 가득 차면 바로 F')
        c.center(y+5,hint,FOG)
        c.center(y+8,'SPACE  결투 시작     M  타이틀     Q  종료',BLACK,JADE)
    if game.warning:
        c.center(y+7,game.warning,RED)
    elif n:
        c.center(y+7,'마지막 승리까지 저장됨',FOG)
