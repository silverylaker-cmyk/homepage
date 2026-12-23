import { Icon } from "@/components/Icon";
import { faqs } from "@/data/site";

export function FaqList({ limit }: { limit?: number }) {
  return <div className="faq-list">{faqs.slice(0, limit).map(faq => <details key={faq.question}><summary><span>{faq.question}</span><Icon name="chevron" size={18} className="faq-chevron" /></summary><p>{faq.answer}</p></details>)}</div>;
}
