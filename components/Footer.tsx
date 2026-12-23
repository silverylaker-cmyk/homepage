import Link from "next/link";
import { site } from "@/data/site";

const links = [
  { href: "/about", label: "병원소개", clinicOnly: true },
  { href: "/care", label: site.clinicOpen ? "진료안내" : "증상·질환" },
  { href: "/visit", label: "이용안내", clinicOnly: true },
  { href: "/examinations", label: "검사안내" },
  { href: "/notices", label: "소식", clinicOnly: true },
  { href: "/health", label: "건강정보" },
  { href: "/fees", label: "비급여 안내", clinicOnly: true },
  { href: "/privacy", label: "개인정보처리방침" },
  { href: "/credits", label: "소재 출처" },
].filter(item => site.clinicOpen || !item.clinicOnly);

export function Footer() {
  return <footer className="site-footer">
    <div className="shell footer-top"><div><div className="footer-eyebrow">EAR · NOSE · THROAT</div><h2>귀 기울여 듣고,<br />이해할 수 있게.</h2></div><Link className="footer-top-link" href="/care">증상·질환 살펴보기 <span aria-hidden="true">↗</span></Link></div>
    <div className="shell footer-bottom"><div><div className="footer-brand"><strong>{site.name}</strong></div><p>귀·코·목 건강 정보를 안내합니다. 이 사이트의 정보는 진료를 대신하지 않습니다.</p></div><nav aria-label="하단 메뉴">{links.map(item => <Link key={item.href} href={item.href}>{item.label}</Link>)}</nav><small>© 2026 {site.name}. 공개 전 검토 중인 사이트입니다.</small></div>
  </footer>;
}
