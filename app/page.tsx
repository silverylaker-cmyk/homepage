import Link from "next/link";
import { CareRows } from "@/components/CareRows";
import { FaqList } from "@/components/FaqList";
import { HomeGuide } from "@/components/HomeGuide";
import { site } from "@/data/site";

export default function Home() {
  return <>
    <HomeGuide />
    <section className="care-section section-pad"><div className="shell"><div className="section-heading"><div><p className="eyebrow">FOCUS AREAS <span>02 / 04</span></p><h2>일상에서 느끼는<br /><em>귀·코·목의 불편함.</em></h2></div><p>자주 묻는 세 가지 분야를<br />먼저 살펴보세요.</p></div><CareRows /><p className="care-note">‘암’은 머리·목 부위의 암과 종양(두경부 종양)에 관한 안내입니다.</p></div></section>
    <section className="philosophy-section section-pad"><div className="shell philosophy-grid"><div><p className="eyebrow">OUR APPROACH <span>03 / 04</span></p><div className="philosophy-mark" aria-hidden="true">“</div></div><div><h2>설명은<br />이해에서 시작합니다.</h2><p>귀·코·목의 증상을 알기 쉬운 말로 풀어 드립니다. 이 사이트의 정보는 진료를 대신하지 않으니, 증상이 계속되면 이비인후과 진료를 받아 보세요.</p><Link className="text-link" href="/care">증상·질환 살펴보기 <span aria-hidden="true">↗</span></Link></div></div></section>
    <section className="practical-section section-pad"><div className="shell"><div className="section-heading"><div><p className="eyebrow">COMMON QUESTIONS <span>04 / 04</span></p><h2>자주 묻는<br /><em>질문.</em></h2></div></div>{site.clinicOpen && <div className="practical-grid"><div className="practical-item"><span className="practical-icon" aria-hidden="true">⌖</span><h3>위치</h3><p>정확한 주소와 교통·주차 정보는 확인 후 안내합니다.</p><Link href="/visit" className="text-link">이용안내 <span aria-hidden="true">↗</span></Link></div><div className="practical-item"><span className="practical-icon" aria-hidden="true">◷</span><h3>진료 일정</h3><p>진료 시간과 휴진 일정은 확정 후 게시합니다.</p><Link href="/visit" className="text-link">방문 정보 <span aria-hidden="true">↗</span></Link></div><div className="practical-item"><span className="practical-icon" aria-hidden="true">₩</span><h3>비급여 안내</h3><p>비급여 항목과 금액은 확정되는 대로 이곳에 게시합니다.</p><Link href="/fees" className="text-link">비급여 안내 <span aria-hidden="true">↗</span></Link></div></div>}<div className="home-faq"><div><p className="eyebrow">COMMON QUESTIONS</p><h3>자주 묻는 질문</h3><Link href="/faq" className="text-link">전체 보기 <span aria-hidden="true">↗</span></Link></div><FaqList limit={3} /></div></div></section>
  </>;
}
