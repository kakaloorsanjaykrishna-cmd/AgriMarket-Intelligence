
interface ActivityItem {
  id: string | number;
  title: string;
  description: string;
  date: string;
  type?: "forecast" | "market" | "report" | "system";
}

interface RecentActivityProps {
  activities?: ActivityItem[];
}

export default function RecentActivity({
  activities = [],
}: RecentActivityProps) {
  return (
    <section className="recent-activity">
      <div className="section-heading">
        <div>
          <h2>Recent Activity</h2>
          <p>Latest platform activity</p>
        </div>
      </div>

      {activities.length === 0 ? (
        <div className="activity-empty">
          <p>No activity records available yet.</p>
          <span>
            Activity will appear here when an activity feed is connected.
          </span>
        </div>
      ) : (
        <div className="activity-list">
          {activities.map((activity) => (
            <article className="activity-item" key={activity.id}>
              <div className={`activity-indicator activity-${activity.type || "system"}`} />

              <div className="activity-content">
                <h3>{activity.title}</h3>
                <p>{activity.description}</p>
                <time dateTime={activity.date}>
                  {new Date(activity.date).toLocaleString("en-IN")}
                </time>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
