// 개원 전에는 병원명·로고·위치·진료시간·예약·비급여·병원소개를 보이지 않습니다.
// 개원 후 clinicOpen을 true로 바꾸고 data/clinic.ts를 채우면 숨긴 메뉴와 문구가 돌아옵니다.
// 이 파일은 브라우저용 코드에도 들어가므로 병원 관련 문구는 data/clinic.ts에만 둡니다.
export const site = {
  name: "귀코목 알지",
  description: "귀·코·목 증상과 건강 정보를 쉽게 찾아보는 곳",
  clinicOpen: false,
};


export type CareId = "rhinitis" | "hearing-tinnitus" | "head-neck-cancer";

export type Tone = "green" | "sky" | "orange";

// 분야별 색은 Apple 건강 앱의 '분류마다 고유 색' 방식을 참고해 사이트 3색(딥그린·하늘·주황)에 하나씩 맞췄습니다.
export const cares: Record<CareId, {
  number: string;
  title: string;
  detailTitle: string;
  area: string;
  subtitle: string;
  summary: string;
  path: string;
  tone: Tone;
  keywords: string[];
}> = {
  rhinitis: {
    number: "01", title: "만성·알레르기 비염", detailTitle: "만성·알레르기 비염", area: "코",
    subtitle: "코막힘·콧물·재채기", summary: "코막힘·콧물·재채기가 반복될 때 알아 두면 좋은 내용을 모았습니다.",
    path: "/care/rhinitis", tone: "green", keywords: ["코막힘", "재채기", "콧물"],
  },
  "hearing-tinnitus": {
    number: "02", title: "난청·이명", detailTitle: "난청·이명", area: "귀",
    subtitle: "듣기 어려움·귀울림", summary: "듣는 일에 변화가 느껴질 때 알아 두면 좋은 내용을 모았습니다.",
    path: "/care/hearing-tinnitus", tone: "sky", keywords: ["듣기 어려움", "귀울림"],
  },
  "head-neck-cancer": {
    number: "03", title: "암", detailTitle: "머리·목의 암", area: "머리·목",
    subtitle: "혹·쉰 목소리·입안 상처", summary: "머리·목 부위의 암과 종양(두경부 종양)에 관한 내용을 모았습니다.",
    path: "/care/head-neck-cancer", tone: "orange", keywords: ["머리·목", "두경부 종양"],
  },
};

export const careList = Object.values(cares);

export type Entry = { slug: string; title: string; date: string; body: string[]; published: boolean };
// Static export requires a generated route for each dynamic template. These
// unpublished records generate only an unlinked 404 until approved content exists.
export const healthArticles: Entry[] = [{ slug: "draft", title: "", date: "", body: [], published: false }];
