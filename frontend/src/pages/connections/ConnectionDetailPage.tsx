import { useParams } from "react-router-dom";

import PageHeader from "../../components/layout/PageHeader";
import { DateText, MacText } from "../../components/ui/format";
import PermissionGate from "../../components/ui/PermissionGate";
import { ErrorState, Skeleton } from "../../components/ui/States";
import StatusBadge from "../../components/ui/StatusBadge";
import { useToast } from "../../components/ui/Toast";
import ConnectionActionBar from "./ConnectionActionBar";
import ChangePlanDialog from "./plan/ChangePlanDialog";
import PlanChangesSection from "./plan/PlanChangesSection";
import SessionsSection from "./SessionsSection";
import StatusHistorySection from "./StatusHistorySection";
import UsageSection from "./UsageSection";
import { useConnection, useConnectionAction } from "./useConnection";

const LIVE: Record<string, string> = {
  online: "অনলাইন",
  offline: "অফলাইন",
  unknown: "অজানা",
};

export default function ConnectionDetailPage() {
  const { id = "" } = useParams();
  const { data: connection, isLoading, error } = useConnection(id);
  const action = useConnectionAction(id);
  const toast = useToast();

  if (isLoading) return <Skeleton rows={5} />;
  if (error || !connection) return <ErrorState message="সংযোগ পাওয়া যায়নি" />;

  return (
    <div>
      <PageHeader
        title={connection.pppoe_username ?? connection.id}
        breadcrumbs={["সংযোগ"]}
        actions={
          <div className="flex flex-wrap gap-2">
            {["pending", "active", "suspended"].includes(connection.status) && (
              <PermissionGate roles={["admin", "billing"]}>
                <ChangePlanDialog
                  connectionId={connection.id}
                  currentPlan={connection.plan}
                />
              </PermissionGate>
            )}
            <PermissionGate roles={["admin", "billing", "noc"]}>
              <ConnectionActionBar
                connection={connection}
                isLoading={action.isPending}
                onAction={(a, reason) =>
                  action.mutate(
                    { action: a, reason },
                    {
                      onSuccess: () => toast("success", "আপডেট হয়েছে"),
                      onError: (e) =>
                        toast(
                          "danger",
                          e.message.includes("unpaid")
                            ? "বকেয়া বিল আছে — আগে পরিশোধ বা মওকুফ করুন"
                            : "ব্যর্থ হয়েছে",
                        ),
                    },
                  )
                }
              />
            </PermissionGate>
          </div>
        }
      />
      <div className="mb-4 flex flex-wrap gap-6 rounded-lg border border-navy/10 bg-white p-4 text-sm">
        <div>
          <div className="text-xs text-navy/50">ধরন</div>
          <div className="font-medium">{connection.type}</div>
        </div>
        <div>
          <div className="text-xs text-navy/50">অবস্থা</div>
          <StatusBadge status={connection.status} />
        </div>
        <div>
          <div className="text-xs text-navy/50">ডিভাইস সিঙ্ক</div>
          <StatusBadge status={connection.sync_status} />
        </div>
        <div>
          <div className="text-xs text-navy/50">লাইভ</div>
          <StatusBadge status={connection.online_status ?? "unknown"} />
          <span className="ml-2 text-xs text-navy/50">
            PPPoE: {LIVE[connection.pppoe_status ?? "unknown"]}
            {connection.onu_status
              ? ` · ONU: ${LIVE[connection.onu_status]}`
              : ""}
          </span>
        </div>
        <div>
          <div className="text-xs text-navy/50">শেষ দেখা</div>
          <DateText value={connection.last_online_at} />
        </div>
      </div>
      <h2 className="mb-2 text-sm font-semibold text-navy">MAC</h2>
      <ul className="space-y-1">
        {connection.macs.map((m) => (
          <li key={m.mac} className="flex items-center gap-2 text-sm">
            <MacText value={m.mac} />
            {!m.is_active && (
              <span className="text-xs text-navy/40">(নিষ্ক্রিয়)</span>
            )}
          </li>
        ))}
        {connection.macs.length === 0 && (
          <p className="text-sm text-navy/50">কোনো MAC নেই</p>
        )}
      </ul>
      <PermissionGate roles={["admin", "billing"]}>
        <PlanChangesSection connectionId={connection.id} />
      </PermissionGate>
      <PermissionGate roles={["admin", "noc", "support"]}>
        <UsageSection connectionId={connection.id} />
        <StatusHistorySection connectionId={connection.id} />
        <SessionsSection connectionId={connection.id} />
      </PermissionGate>
    </div>
  );
}
