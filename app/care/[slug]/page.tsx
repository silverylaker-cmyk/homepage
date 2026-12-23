import Link from "next/link";
import { notFound } from "next/navigation";
import { BookingAction } from "@/components/BookingAction";
import { Icon } from "@/components/Icon";
import { PageIntro } from "@/components/PageIntro";
import { cares, careList, site, type CareId } from "@/data/site";

export function generateStaticParams() { return Object.keys(cares).map(slug => ({ slug })); }
export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) { const { slug } = await params; const care = cares[slug as CareId]; return { title: care?.detailTitle ?? "증상·질환" }; }

export default async function CareDetail({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const care = cares[slug as CareId];
  if (!care) notFound();
  return <>
    <PageIntro label={`${care.area} · ${care.number}`} tone={care.tone} title={care.detailTitle} description={care.subtitle} />
    <section className="content-section shell detail-grid">
      <div className="detail-main">
        <div className="card content-block"><h2>이런 불편이 있나요?</h2><p>{care.summary}</p><p>언제부터, 얼마나 자주 불편했는지 메모해 두면 진료받을 때 도움이 됩니다. 이 페이지의 정보는 진료를 대신하지 않습니다.</p></div>
        <div className="card content-block"><h2>더 알아보기</h2><p>증상과 검사에 관한 자세한 정보는 검토를 마친 뒤 이곳에 더하겠습니다.</p>{slug === "head-neck-cancer" && <div className="notice-box">두경부 종양은 머리·목 부위의 종양을 가리키며, 양성과 악성을 모두 포함할 수 있습니다. 이 페이지의 ‘암’ 표기는 환자가 관련 안내를 찾기 쉽도록 사용합니다.</div>}</div>
        {site.clinicOpen && <><div className="card content-block"><h2>방문 전 확인</h2><p>진료 시간과 예약 방법이 확정되면 이용안내에 게시합니다.</p><Link href="/visit" className="text-link">이용안내 ↗</Link></div><div className="card content-block"><h2>예약</h2><BookingAction /></div></>}
      </div>
      <aside className="detail-side">
        <div className={`card content-block tone-${care.tone}`}><h2 className="side-title">관련 키워드</h2><div className="mini-list">{care.keywords.map(keyword => <span key={keyword}>{keyword}</span>)}</div></div>
        <nav className="card list-card" aria-label="다른 증상·질환">
          <h2 className="side-title">다른 증상·질환</h2>
          {careList.filter(item => item.path !== care.path).map(item => <Link key={item.path} href={item.path} className={`list-row tone-${item.tone}`}><span className="tone-dot" aria-hidden="true" /><span>{item.title}</span><Icon name="chevron" size={16} /></Link>)}
          <Link href="/care" className="list-row back"><span>← 전체 보기</span></Link>
        </nav>
      </aside>
    </section>
  </>;
}
