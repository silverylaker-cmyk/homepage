import { site } from "./site";

// 메뉴 목록은 서버(layout)에서 골라 머리글에 넘깁니다.
// 개원 전에는 병원 메뉴 이름이 브라우저용 코드에 들어가지 않게 여기서 걸러 냅니다.
export type NavItem = { href: string; label: string };

const all = [
  { href: "/", label: "홈" },
  { href: "/about", label: "병원소개", clinicOnly: true },
  { href: "/care", label: site.clinicOpen ? "진료안내" : "증상·질환" },
  { href: "/examinations", label: "검사" },
  { href: "/health", label: "건강정보" },
  { href: "/visit", label: "이용안내", clinicOnly: true },
  { href: "/faq", label: "자주 묻는 질문" },
];

export const mainNav: NavItem[] = all.filter(item => site.clinicOpen || !item.clinicOnly).map(({ href, label }) => ({ href, label }));
export const extraNav: NavItem[] = [...(site.clinicOpen ? [{ href: "/fees", label: "비급여 안내" }] : []), { href: "/privacy", label: "개인정보처리방침" }];
