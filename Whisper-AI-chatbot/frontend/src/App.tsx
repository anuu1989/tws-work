import { useAppSelector, useAppDispatch } from "./store/hooks";
import { setDomain } from "./store/slices/domainSlice";
import MainLayout from "./components/MainLayout";
import DomainSelection from "./components/DomainSelection";
import { WebSocketProvider } from "./contexts/WebSocketProvider";
import { SettingsProvider } from "./contexts/SettingsContext";
import type { Domain } from "./store/slices/domainSlice";
import "./App.css";

function App() {
  const dispatch = useAppDispatch();
  const selectedDomain = useAppSelector((state) => state.domain.selectedDomain);

  const handleDomainSelect = (domain: Domain) => {
    dispatch(setDomain(domain));
  };

  if (!selectedDomain) {
    return <DomainSelection onSelectDomain={handleDomainSelect} />;
  }

  return (
    <SettingsProvider>
      <WebSocketProvider>
        <MainLayout />
      </WebSocketProvider>
    </SettingsProvider>
  );
}

export default App;
