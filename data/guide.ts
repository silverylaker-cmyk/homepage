import type { CareId } from "./site";

// 첫 화면 질문 입력창의 정적 매칭 데이터입니다.
// 서버나 외부 API 없이 브라우저 안에서만 대조하며, 입력한 문장은 저장하지 않습니다.
// 답변 문장은 원장 검토 전 초안입니다. 개인 증상을 진단하는 표현, 효과를 약속하는 표현은 넣지 않습니다.

export type RegionId = "ear" | "nose" | "mouth" | "throat";
export type GuideTopic = CareId | "visit" | "booking";

type Keyword = { word: string; weight?: number };

export const guideTopics: Record<GuideTopic, {
  label: string;
  answer: string;
  region?: RegionId;
  link: { href: string; label: string };
  keywords: Keyword[];
}> = {
  rhinitis: {
    label: "코 진료 안내",
    answer: "코막힘·콧물·재채기가 반복되면 만성·알레르기 비염 진료에서 살펴봅니다. 증상이 언제, 얼마나 자주 생기는지 메모해 오시면 진료에 도움이 됩니다.",
    region: "nose",
    link: { href: "/care/rhinitis", label: "만성·알레르기 비염 안내 보기" },
    keywords: [
      { word: "코막힘" }, { word: "코가막" }, { word: "코막" }, { word: "콧물" }, { word: "재채기" },
      { word: "비염" }, { word: "알레르기" }, { word: "축농" }, { word: "코가간지" }, { word: "코간지" },
      { word: "후비루" }, { word: "냄새" }, { word: "코", weight: 0.5 },
    ],
  },
  "hearing-tinnitus": {
    label: "귀 진료 안내",
    answer: "듣기 어려움이나 귀울림은 난청·이명 진료에서 살펴봅니다. 갑자기 한쪽 귀가 잘 안 들리면 기다리지 말고 가능한 빨리 진료를 받으세요.",
    region: "ear",
    link: { href: "/care/hearing-tinnitus", label: "난청·이명 안내 보기" },
    keywords: [
      { word: "이명" }, { word: "난청" }, { word: "귀울림" }, { word: "먹먹" }, { word: "안들" },
      { word: "잘안들" }, { word: "삐소리" }, { word: "삐-" }, { word: "윙소리" }, { word: "소리가나" },
      { word: "보청기" }, { word: "청력" }, { word: "귀", weight: 0.5 },
    ],
  },
  "head-neck-cancer": {
    label: "머리·목 진료 안내",
    answer: "목이나 턱 아래의 혹, 오래가는 쉰 목소리, 잘 낫지 않는 입안 상처는 머리·목 부위 진료에서 살펴봅니다. 몇 주 넘게 계속되면 진료를 받아 보세요.",
    region: "throat",
    link: { href: "/care/head-neck-cancer", label: "머리·목의 암 안내 보기" },
    keywords: [
      { word: "혹" }, { word: "멍울" }, { word: "덩어리" }, { word: "쉰목소리" }, { word: "목소리" },
      { word: "목이쉬" }, { word: "목쉼" }, { word: "입안" }, { word: "혀" }, { word: "구내염" },
      { word: "삼키" }, { word: "이물감" }, { word: "편도" }, { word: "침샘" }, { word: "암" },
      { word: "종양" }, { word: "목", weight: 0.5 },
    ],
  },
  visit: {
    label: "진료시간·위치",
    answer: "진료 시간과 정확한 위치는 확정되면 이용안내에 게시합니다. 신매역 인근에서 개원을 준비하고 있습니다.",
    link: { href: "/visit", label: "이용안내 보기" },
    keywords: [
      { word: "진료시간" }, { word: "몇시" }, { word: "시간" }, { word: "휴진" }, { word: "주말" },
      { word: "토요일" }, { word: "일요일" }, { word: "공휴일" }, { word: "점심" }, { word: "위치" },
      { word: "주소" }, { word: "주차" }, { word: "오시는길" }, { word: "신매" }, { word: "어디", weight: 0.5 },
    ],
  },
  booking: {
    label: "예약 안내",
    answer: "예약 방법은 개원 전에 이용안내에서 알려드립니다.",
    link: { href: "/visit", label: "이용안내 보기" },
    keywords: [{ word: "예약" }, { word: "접수" }, { word: "대기" }],
  },
};

// 응급·긴급 표현은 분류보다 먼저 확인합니다.
export const emergencyWords = [
  "숨이안", "숨을못", "숨쉬기힘", "숨쉬기어", "호흡곤란", "숨막", "피가멈추지", "피가안멈", "코피가안멈",
  "피를토", "의식", "쓰러",
];
export const urgentWords = ["갑자기안들", "갑자기들리지", "갑자기한쪽", "얼굴이마비", "얼굴마비", "입이돌아", "얼굴한쪽"];

export const guideExamples = ["코막힘이 오래가요", "귀에서 소리가 나요", "목에 혹이 만져져요", "진료시간이 궁금해요"];

export type GuideResult =
  | { kind: "emergency" }
  | { kind: "urgent" }
  | { kind: "topic"; topic: GuideTopic; region?: RegionId }
  | { kind: "none" };

export function matchQuestion(question: string): GuideResult {
  // "혹시"의 "혹"이 혹(덩어리)으로 잡히지 않게 먼저 지웁니다.
  const text = question.replace(/\s+/g, "").replace(/혹시/g, "");
  if (!text) return { kind: "none" };
  if (emergencyWords.some(word => text.includes(word))) return { kind: "emergency" };
  if (urgentWords.some(word => text.includes(word))) return { kind: "urgent" };

  let best: { topic: GuideTopic; score: number } | null = null;
  for (const [topic, data] of Object.entries(guideTopics) as [GuideTopic, (typeof guideTopics)[GuideTopic]][]) {
    const score = data.keywords.reduce((sum, keyword) => sum + (text.includes(keyword.word) ? keyword.weight ?? 1 : 0), 0);
    if (score > 0 && (!best || score > best.score)) best = { topic, score };
  }
  if (!best) return { kind: "none" };

  let region = guideTopics[best.topic].region;
  if (best.topic === "head-neck-cancer" && /입안|혀|구내염|잇몸|입술/.test(text)) region = "mouth";
  return { kind: "topic", topic: best.topic, region };
}
