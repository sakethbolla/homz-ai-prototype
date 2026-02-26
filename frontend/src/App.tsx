import { useState } from "react";
import Layout from "./components/Layout";
import SearchChat from "./components/SearchChat";
import DecisionView from "./components/DecisionView";
import WorkflowWizard from "./components/WorkflowWizard";

type Tab = "search" | "decide" | "workflow";

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>("search");

  return (
    <Layout activeTab={activeTab} onTabChange={setActiveTab}>
      {activeTab === "search" && <SearchChat />}
      {activeTab === "decide" && <DecisionView />}
      {activeTab === "workflow" && <WorkflowWizard />}
    </Layout>
  );
}
