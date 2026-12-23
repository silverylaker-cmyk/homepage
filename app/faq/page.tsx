import { FaqList } from "@/components/FaqList";
import { PageIntro } from "@/components/PageIntro";

export const metadata = { title: "자주 묻는 질문" };

export default function FaqPage() { return <><PageIntro title="자주 묻는 질문" description="이 사이트와 귀·코·목 정보에 관해 자주 묻는 내용을 모았습니다." /><section className="content-section shell content-narrow"><FaqList /></section></>; }
