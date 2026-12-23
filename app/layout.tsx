import type { Metadata } from "next";
import "./globals.css";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { clinic } from "@/data/clinic";
import { extraNav, mainNav } from "@/data/nav";
import { site } from "@/data/site";

export const metadata: Metadata = {
  title: { default: site.name, template: `%s | ${site.name}` },
  description: `${site.name}. ${site.description}. 만성·알레르기 비염, 난청·이명, 머리·목의 암 정보.`,
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="ko" data-scroll-behavior="smooth"><body><a href="#main" className="skip-link">본문으로 바로가기</a><Header siteName={site.name} nav={mainNav} extra={extraNav} booking={site.clinicOpen && clinic.bookingUrl ? { href: clinic.bookingUrl, label: "네이버 예약" } : null} /><main id="main">{children}</main><Footer />{site.clinicOpen && clinic.bookingUrl ? <a className="mobile-booking" href={clinic.bookingUrl} target="_blank" rel="noopener noreferrer">네이버 예약 ↗</a> : null}</body></html>;
}
