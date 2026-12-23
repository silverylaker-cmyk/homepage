import Link from "next/link";
import { CareRows } from "@/components/CareRows";
import { FaqList } from "@/components/FaqList";
import { HomeGuide } from "@/components/HomeGuide";
import { Icon } from "@/components/Icon";
import { site } from "@/data/site";

export default function Home() {
  return <>
    <HomeGuide />
    <section className="home-section shell" aria-labelledby="care-title">
      <div className="section-head"><div><h2 id="care-title">증상·질환</h2><p>자주 찾는 세 가지 분야입니다.</p></div><Link className="see-all" href="/care">전체 보기<Icon name="chevron" size={16} /></Link></div>
      <CareRows />
      <p className="care-note">‘암’은 머리·목 부위의 암과 종양(두경부 종양)에 관한 안내입니다.</p>
    </section>
    {site.clinicOpen && <section className="home-section shell" aria-label="방문 정보"><div className="card-grid three"><Link href="/visit" className="card link-card"><h3>위치</h3><p>정확한 주소와 교통·주차 정보는 확인 후 안내합니다.</p></Link><Link href="/visit" className="card link-card"><h3>진료 일정</h3><p>진료 시간과 휴진 일정은 확정 후 게시합니다.</p></Link><Link href="/fees" className="card link-card"><h3>비급여 안내</h3><p>비급여 항목과 금액은 확정되는 대로 이곳에 게시합니다.</p></Link></div></section>}
    <section className="home-section shell" aria-labelledby="faq-title">
      <div className="section-head"><div><h2 id="faq-title">자주 묻는 질문</h2></div><Link className="see-all" href="/faq">전체 보기<Icon name="chevron" size={16} /></Link></div>
      <div className="home-bottom-grid">
        <FaqList limit={3} />
        <div className="card info-card"><span className="empty-icon"><Icon name="info" size={24} /></span><h3>설명은 이해에서 시작합니다.</h3><p>귀·코·목의 증상을 알기 쉬운 말로 풀어 드립니다. 이 사이트의 정보는 진료를 대신하지 않으니, 증상이 계속되면 이비인후과 진료를 받아 보세요.</p></div>
      </div>
    </section>
  </>;
}
