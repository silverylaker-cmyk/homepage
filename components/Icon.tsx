// 이 사이트를 위해 직접 그린 단순한 선 아이콘입니다. 외부 아이콘 세트는 쓰지 않습니다.
const paths = {
  home: "M4 11.2 12 4.5l8 6.7V20a1 1 0 0 1-1 1h-4.5v-6h-5v6H5a1 1 0 0 1-1-1z",
  list: "M5 6.5h14M5 12h14M5 17.5h9",
  book: "M5 5.5A1.5 1.5 0 0 1 6.5 4H12v15H6.5A1.5 1.5 0 0 0 5 20.5zm14 0A1.5 1.5 0 0 0 17.5 4H12v15h5.5a1.5 1.5 0 0 1 1.5 1.5z",
  question: "M12 21a9 9 0 1 0-8.2-5.3L3 21l5.3-.8A9 9 0 0 0 12 21zm-2.6-11.2a2.7 2.7 0 1 1 3.9 2.4c-.8.4-1.3 1-1.3 1.8v.5m0 2.8v.1",
  flask: "M9.5 3.5h5M10.5 3.5v5.2L5 18.4A1.8 1.8 0 0 0 6.6 21h10.8a1.8 1.8 0 0 0 1.6-2.6l-5.5-9.7V3.5M7.6 14.5h8.8",
  chevron: "m9.5 6 6 6-6 6",
  arrow: "M12 19V5m-6 6 6-6 6 6",
  info: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zm0-10.5V16m0-8.2v.1",
  shield: "M12 3.5 5 6.2v5.3c0 4.4 3 7.9 7 9 4-1.1 7-4.6 7-9V6.2z",
  search: "M10.8 18a7.2 7.2 0 1 0 0-14.4 7.2 7.2 0 0 0 0 14.4zm5.2-2 4.5 4.5",
} as const;

export type IconName = keyof typeof paths;

export function Icon({ name, size = 22, className }: { name: IconName; size?: number; className?: string }) {
  return <svg className={className} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false"><path d={paths[name]} /></svg>;
}
