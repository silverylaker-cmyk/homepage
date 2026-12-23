import { site } from "@/data/site";
import { notFound } from "next/navigation";
import { FeeSearch } from "@/components/FeeSearch";
import { PageIntro } from "@/components/PageIntro";

export const metadata = { title: site.clinicOpen ? "비급여 진료비 안내" : "페이지를 찾을 수 없어요" };

export default function FeesPage() { if (!site.clinicOpen) notFound(); return <><PageIntro title="비급여 진료비 안내" description="확인된 비급여 항목과 금액을 이곳에 게시합니다." /><section className="content-section shell"><FeeSearch emptyText="비급여 항목과 금액을 확인한 뒤 게시합니다." /></section></>; }
