import { Icon, type IconName } from "@/components/Icon";

export function EmptyState({ icon, title, children }: { icon: IconName; title: string; children: React.ReactNode }) {
  return <div className="empty-content card"><span className="empty-icon"><Icon name={icon} size={26} /></span><h2>{title}</h2><p>{children}</p></div>;
}
