import type { ReactNode } from "react";
import type { Tone } from "@/data/site";

// 큰 제목을 왼쪽에 두는 페이지 머리말입니다.
export function PageIntro({ label, tone, title, description, children }: { label?: string; tone?: Tone; title: string; description?: string; children?: ReactNode }) {
  return <section className="page-intro shell">
    {label && <p className={`tone-label ${tone ? `tone-${tone}` : ""}`}><span className="tone-dot" aria-hidden="true" />{label}</p>}
    <h1>{title}</h1>
    {description && <p className="page-intro-description">{description}</p>}
    {children}
  </section>;
}
