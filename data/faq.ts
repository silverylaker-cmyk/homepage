import { clinicFaqs } from "./clinic";
import { site } from "./site";

const infoFaqs = [
  { question: "이 사이트에서 진료나 예약을 할 수 있나요?", answer: "아니요. 귀·코·목 증상과 건강 정보를 쉽게 찾아보도록 돕는 사이트입니다. 증상이 계속되면 가까운 이비인후과에서 진료를 받아 보세요." },
];
export const faqs = [
  ...(site.clinicOpen ? clinicFaqs : infoFaqs),
  { question: "암과 두경부 종양은 같은 뜻인가요?", answer: "두경부 종양에는 양성과 악성 종양이 모두 포함될 수 있습니다. 이 사이트의 ‘암’ 안내는 머리·목 부위의 암과 종양에 관한 정보를 찾기 쉽게 표시한 것입니다." },
];
