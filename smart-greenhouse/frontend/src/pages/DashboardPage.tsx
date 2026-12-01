import {
  useEffect,
  useState,
} from "react";

import DeviceList from "../components/devices/DeviceList";
import LocationConfigWizard from "../components/config/LocationConfigWizard";
import OverviewPanel from "../components/overview/OverviewPanel";
import ExecutionLog from "../components/ExecutionLog";
import CommandPanel from "../components/commands/CommandPanel";
import EventFeed from "../components/alerts/EventFeed";
import StrategyPanel from "../features/automation/StrategyPanel";
import SensorList from "../features/sensors/SensorList";

import {
  getRealtimeStatus,
  subscribeRealtime,
  subscribeRealtimeStatus,
  type RealtimeStatus,
} from "../services/realtime";


export default function DashboardPage() {
  const [
    realtimeStatus,
    setRealtimeStatus,
  ] = useState<RealtimeStatus>(
    getRealtimeStatus(),
  );


  useEffect(() => {
    // Keep the dashboard WebSocket active
    // even if an individual child component
    // is temporarily not listening to events.
    const unsubscribeRealtime =
      subscribeRealtime(() => {
        // Individual dashboard components
        // handle the events they care about.
      });

    const unsubscribeStatus =
      subscribeRealtimeStatus(
        (status) => {
          setRealtimeStatus(status);
        },
      );

    return () => {
      unsubscribeStatus();
      unsubscribeRealtime();
    };
  }, []);


  return (
    <div>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl font-bold text-gray-900">
          Greenhouse Dashboard
        </h2>

        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-gray-500">
            Live connection
          </span>

          <span
            className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold ${
              realtimeStatus ===
              "connected"
                ? "bg-green-100 text-green-700"
                : realtimeStatus ===
                    "connecting"
                  ? "bg-yellow-100 text-yellow-700"
                  : "bg-red-100 text-red-700"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                realtimeStatus ===
                "connected"
                  ? "bg-green-500"
                  : realtimeStatus ===
                      "connecting"
                    ? "bg-yellow-500"
                    : "bg-red-500"
              }`}
            />

            {realtimeStatus ===
            "connected"
              ? "Connected"
              : realtimeStatus ===
                  "connecting"
                ? "Connecting"
                : "Down"}
          </span>
        </div>
      </div>


      <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
        <section
          id="overview"
          className="rounded-xl border bg-white p-6 shadow-sm md:col-span-2 xl:col-span-3"
        >
          <h3 className="mb-4 text-lg font-semibold text-gray-900">
            Overview
          </h3>

          <OverviewPanel />
        </section>


        <section
          id="sensors"
          className="rounded-xl border bg-white p-6 shadow-sm"
        >
          <h3 className="mb-4 text-lg font-semibold text-gray-900">
            Sensors
          </h3>

          <SensorList />
        </section>


        <section
          id="devices"
          className="rounded-xl border bg-white p-6 shadow-sm md:col-span-2"
        >
          <h3 className="mb-4 text-lg font-semibold text-gray-900">
            Devices
          </h3>

          <DeviceList />
        </section>


        <section
          id="configuration"
          className="rounded-xl border bg-white p-6 shadow-sm md:col-span-2 xl:col-span-3"
        >
          <h3 className="mb-4 text-lg font-semibold text-gray-900">
            Configuration
          </h3>

          <LocationConfigWizard />
        </section>


        <section
          id="automation"
          className="md:col-span-2 xl:col-span-3"
        >
          <StrategyPanel />
        </section>


        <section
          id="controls"
          className="rounded-xl border bg-white p-6 shadow-sm md:col-span-2 xl:col-span-3"
        >
          <CommandPanel />

          <div className="mt-10 border-t pt-8">
            <ExecutionLog />
          </div>
        </section>


        <section
          id="events"
          className="rounded-xl border bg-white p-6 shadow-sm md:col-span-2 xl:col-span-3"
        >
          <EventFeed />
        </section>
      </div>
    </div>
  );
}