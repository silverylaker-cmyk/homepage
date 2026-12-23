import Link from "next/link";
import { EmptyState } from "@/components/EmptyState";
import { Icon } from "@/components/Icon";
import { PageIntro } from "@/components/PageIntro";
import { healthArticles } from "@/data/site";

export const metadata = { title: "건강정보" };
export default function HealthPage() { const published = healthArticles.filter(item => item.published); return <><PageIntro title="건강정보" description="의료진 검토를 마친 정보부터 게시합니다." /><section className="content-section shell">{published.length ? <div className="card list-card">{published.map(item => <Link className="list-row" href={`/health/${item.slug}`} key={item.slug}><span>{item.title}</span><small>{item.date}</small><Icon name="chevron" size={16} /></Link>)}</div> : <EmptyState icon="book" title="게시된 글이 없습니다.">검토된 건강정보가 준비되면 이곳에서 살펴보실 수 있습니다.</EmptyState>}</section></>; }
