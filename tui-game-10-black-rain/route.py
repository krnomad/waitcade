"""Night itinerary. Each word is one simultaneous formation, in arrival order."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Mission:
    name: str
    rule: str
    formations: str
    wind: int = 0
    cover: bool = False

    @property
    def packs(self):
        return self.formations.split()


# w shoulders, c shell, f fins, b bell, x mirage, h hand, o eye
M = Mission
ROUTE = [
    ('외곽선', '끊긴 전신선을 따라 항구의 구조 신호를 찾는다.', [
        M('첫 물보라', 'hunt', 'w w ww w ww ww www ww www'),
        M('배수로', 'hunt', 'c cc wc cw cc wcc cwc ccw'),
        M('철새길', 'hunt', 'f ff wf fc fw cf wff fwc'),
        M('합류점', 'hunt', 'wc cf fw wcw cfc fwf wcf cfw'),
    ]),
    ('방풍림', '바람을 타고 흰 물보라가 밀린다. 표면의 물을 따라가라.', [
        M('동풍', 'hunt', 'ww wf fc wfc ffw ccf wwc cfw', -1),
        M('역풍', 'hunt', 'fc ww cf cfw wfc ccc ffw fwc', 1),
        M('갈대벽', 'hunt', 'ww wc cf fw wcc wfw cfc fwc', 1, True),
        M('돌풍', 'hunt', 'cf wfc fcw ccf wff www cfw fcc', 2, True),
    ]),
    ('유리항', '부두에 물을 거꾸로 뿜는 잔상이 나타났다.', [
        M('허상', 'hunt', 'wx xc fx xww cxf fwx xcc xff wxc'),
        M('반사광', 'hunt', 'xxw cxf ffx xwc wcx cwf cfx xfw wcw', -1),
        M('부표', 'guard', 'ww cw fc wcf cwx xfw fwc ccf', 1),
        M('방파제', 'guard', 'fc wwc cxf wcw fcw xcf cfc wff', 2, True),
    ]),
    ('등대섬', '무너진 등대의 불씨를 지켜 구조선을 불러라.', [
        M('점등', 'guard', 'cw fw cf fwc wcc wfc ffw ccf'),
        M('암초', 'guard', 'ww cfx fcw cwc wwf xcf cff wfc', -1, True),
        M('신호 순서', 'chain', 'ww cc ff cfw wfc ffc cwc fwc'),
        M('해무', 'chain', 'wc xcf wwf fcx ccf wcw ffw xcw wcx', 2),
    ]),
    ('잠긴 성당', '금속성 껍데기 안으로 하얀 물줄기가 샌다.', [
        M('종소리', 'hunt', 'b bb wb bc fb wbb cfb bbw bfc'),
        M('회랑', 'hunt', 'bxw cbb fbx wcb bbf xbc fwf bfc', -1),
        M('성가대', 'chain', 'bw bc bf wbc bfw fcb wbb cfb', 1),
        M('종탑', 'guard', 'wb cb fbw bxc wbc cbb fcb bfw', 2, True),
    ]),
    ('수상 시장', '마지막 피난선이 출항한다. 황금 돛은 사선 밖에 둔다.', [
        M('출항', 'escort', 'ww cw wf fc wcw cfw fwc ccw'),
        M('어망', 'escort', 'cf fw cfx www xfc ccf wfc xww cfc', 1),
        M('잔교', 'escort', 'ww cw fwc cwb wcf wfb ccw fwf', -1, True),
        M('급류', 'escort', 'wb cfx fcw bcw xwf cfc wbf wcb', 2),
    ]),
    ('대수문', '수문 양편의 괴물을 번갈아 제거해 물길을 열어라.', [
        M('좌현', 'cross', 'ww cc ff wc cf fw wb bc bf wc cf', 1),
        M('우현', 'cross', 'wxc cxf fxw bxc wxf fxb cxw bxf wxb fc', -1),
        M('갑문', 'chain', 'bcf bfw cwb wfc fbx cbw bfc wcw', 2, True),
        M('역류', 'cross', 'bf fc cb bw wxb fxw bxc cxf bxf wc', 2, True),
    ]),
    ('침몰가', '피난선의 마지막 정박지에서 거인의 손을 떼어내라.', [
        M('손자국', 'hunt', 'h hh hw ch hf hh wh hc fh hh'),
        M('닻줄', 'guard', 'hw cf hxh wch fwc hxw bcf hh hc', -1),
        M('포위', 'escort', 'hc hw fch hxf wcw cfh xhw hb hf', 1),
        M('이안', 'escort', 'hh fb whc bcw xhf chw hxb hf hh', 2, True),
    ]),
    ('폭풍안', '눈으로 이어지는 빗줄기를 찾아 거인의 분신을 끊는다.', [
        M('외피', 'chain', 'hwb fcw bch hxf cbw fwh bcf hh', -1, True),
        M('쌍문', 'cross', 'hh hb bh hf fh hc ch hxw bxh hh', 2),
        M('눈동자', 'siege', 'hh o hw hc o hh bo hf hh o', 1),
        M('눈물', 'siege', 'hxh bo whc o hh xo bfh hxh co o', 2, True),
    ]),
    ('새벽선', '배가 바다에 닿을 때까지 지켜라. 끝은 거인의 심장이다.', [
        M('마지막 배', 'escort', 'hfw cxb hcw bfc xhh wbf cch hh', 2, True),
        M('최후의 불', 'guard', 'bwc hxf cfh hbw bxf wch xhh bfc', -1, True),
        M('폭풍 절단', 'chain', 'hxh bcf whb fhc bxh cwb hfw hh', 2, True),
        M('거인의 심장', 'siege', 'hh xbo hcw hh fo hxh bcf hwh hh hoh', 2, True),
    ]),
]
MISSIONS = [(area, story, m) for area, story, group in ROUTE for m in group]
