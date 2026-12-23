"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { clinic, site } from "@/data/site";

// clinicOnly 메뉴는 개원 전(site.clinicOpen=false)에는 보이지 않습니다.
const nav = [
  { href: "/about", label: "병원소개", clinicOnly: true },
  { href: "/care", label: site.clinicOpen ? "진료안내" : "증상·질환" },
  { href: "/visit", label: "이용안내", clinicOnly: true },
  { href: "/faq", label: "자주 묻는 질문" },
].filter(item => site.clinicOpen || !item.clinicOnly);

export function Header() {
  const [open, setOpen] = useState(false);
  const path = usePathname();
  const menuButton = useRef<HTMLButtonElement>(null);
  const close = () => setOpen(false);
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") { close(); menuButton.current?.focus(); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);
  return <header className="site-header">
    <div className="header-inner shell">
      <Link href="/" className="wordmark" onClick={close} aria-label={`${site.name} 홈`}><span>귀코목 <small>알지</small></span></Link>
      <nav className="desktop-nav" aria-label="주 메뉴">{nav.map(item => <Link key={item.href} href={item.href} aria-current={path === item.href ? "page" : undefined}>{item.label}</Link>)}</nav>
      <div className="header-actions">{site.clinicOpen && <Link href="/fees" className="fee-link">비급여 안내 <span aria-hidden="true">↗</span></Link>}{site.clinicOpen && clinic.bookingUrl && <a className="header-booking ready" href={clinic.bookingUrl} target="_blank" rel="noopener noreferrer">네이버 예약 ↗</a>}</div>
      <button ref={menuButton} className="menu-toggle" type="button" aria-expanded={open} aria-controls="mobile-menu" onClick={() => setOpen(!open)}>{open ? "닫기" : "메뉴"}<span aria-hidden="true">{open ? "×" : "☰"}</span></button>
    </div>
    <nav id="mobile-menu" className={`mobile-nav ${open ? "open" : ""}`} aria-label="모바일 메뉴" aria-hidden={!open} inert={!open}>
      {nav.map(item => <Link key={item.href} href={item.href} onClick={close}>{item.label}<span aria-hidden="true">↗</span></Link>)}
      {site.clinicOpen && <Link href="/fees" onClick={close}>비급여 안내<span aria-hidden="true">↗</span></Link>}
    </nav>
  </header>;
}
