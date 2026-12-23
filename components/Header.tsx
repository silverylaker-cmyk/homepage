"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Icon, type IconName } from "@/components/Icon";
import type { NavItem } from "@/data/nav";

// 모바일 하단 탭 막대: 자주 쓰는 네 곳만 둡니다.
const tabs: { href: string; label: string; icon: IconName }[] = [
  { href: "/", label: "홈", icon: "home" },
  { href: "/care", label: "증상·질환", icon: "list" },
  { href: "/health", label: "건강정보", icon: "book" },
  { href: "/faq", label: "질문", icon: "question" },
];

const normalize = (path: string | null) => (path && path !== "/" ? path.replace(/\/+$/, "") : "/");
const isCurrent = (path: string, href: string) => href === "/" ? path === "/" : path === href || path.startsWith(`${href}/`);

export function Header({ siteName, nav, extra, booking }: { siteName: string; nav: NavItem[]; extra: NavItem[]; booking?: { href: string; label: string } | null }) {
  const [open, setOpen] = useState(false);
  const path = normalize(usePathname());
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
  return <>
    <header className="site-header">
      <div className="header-inner shell">
        <Link href="/" className="wordmark" onClick={close} aria-label={`${siteName} 홈`}>귀코목 <b>알지</b></Link>
        <nav className="desktop-nav" aria-label="주 메뉴">{nav.map(item => <Link key={item.href} href={item.href} aria-current={isCurrent(path, item.href) ? "page" : undefined}>{item.label}</Link>)}</nav>
        {booking && <a className="header-booking" href={booking.href} target="_blank" rel="noopener noreferrer">{booking.label} <span aria-hidden="true">↗</span></a>}
        <button ref={menuButton} className="menu-toggle" type="button" aria-expanded={open} aria-controls="mobile-menu" onClick={() => setOpen(!open)}>{open ? "닫기" : "메뉴"}</button>
      </div>
      <nav id="mobile-menu" className={`mobile-nav shell ${open ? "open" : ""}`} aria-label="모바일 메뉴" aria-hidden={!open} inert={!open}>
        {[...nav, ...extra].map(item => <Link key={item.href} href={item.href} onClick={close} aria-current={isCurrent(path, item.href) ? "page" : undefined}>{item.label}<Icon name="chevron" size={18} /></Link>)}
      </nav>
    </header>
    <nav className="tab-bar" aria-label="하단 탭">
      {tabs.map(tab => <Link key={tab.href} href={tab.href} aria-current={isCurrent(path, tab.href) ? "page" : undefined}><Icon name={tab.icon} /><span>{tab.label}</span></Link>)}
    </nav>
  </>;
}
