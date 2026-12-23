import { EmptyState } from "@/components/EmptyState";
import { PageIntro } from "@/components/PageIntro";

export const metadata = { title: "개인정보처리방침" };
export default function PrivacyPage() { return <><PageIntro title="개인정보처리방침" description="실제 운영 방식과 담당 정보를 확인한 뒤 게시합니다." /><section className="content-section shell"><EmptyState icon="shield" title="방침 확인 중">이 사이트에는 이름이나 연락처를 입력하는 곳이 없고, 질문 입력창에 적은 내용도 저장하지 않습니다. 운영 주체와 문의처가 확정되면 실제 운영 방식에 맞춰 방침을 게시하겠습니다.</EmptyState></section></>; }
