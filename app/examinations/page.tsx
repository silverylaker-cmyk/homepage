import { EmptyState } from "@/components/EmptyState";
import { PageIntro } from "@/components/PageIntro";

export const metadata = { title: "검사안내" };

export default function ExaminationsPage() { return <><PageIntro title="검사안내" description="귀·코·목 검사의 종류와 과정, 준비사항을 쉽게 풀어 안내할 예정입니다." /><section className="content-section shell"><EmptyState icon="flask" title="검사 정보 준비 중">이비인후과에서 흔히 하는 검사가 무엇을 보는지, 어떻게 진행되는지 검토를 마친 뒤 이곳에 게시하겠습니다.</EmptyState></section></>; }
