import { notFound } from "next/navigation";
import Link from "next/link";
import { PageIntro } from "@/components/PageIntro";
import { notices } from "@/data/clinic";
import { site } from "@/data/site";

export const metadata = { title: site.clinicOpen ? "소식" : "페이지를 찾을 수 없어요" };
export default function NoticesPage() { if (!site.clinicOpen) notFound(); const published = notices.filter(item => item.published); return <><PageIntro title="소식" description="진료 일정과 운영에 관한 소식을 안내합니다." /><section className="content-section shell">{published.length ? <div className="link-list">{published.map(item => <Link href={`/notices/${item.slug}`} key={item.slug}>{item.title}<span>{item.date} ↗</span></Link>)}</div> : <div className="empty-content"><h2>등록된 소식이 없습니다.</h2><p>확인된 운영 공지가 있으면 이곳에 게시하겠습니다.</p></div>}</section></>; }
