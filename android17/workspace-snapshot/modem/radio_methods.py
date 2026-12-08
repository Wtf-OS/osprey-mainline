custom_methods = {
 ('network','getSignalStrength'): '''
  radio::network::SignalStrength signal;
  const auto error=readSignal(signal);
  if (response) response->getSignalStrengthResponse(info(serial,error),signal);''',
 ('network','getVoiceRegistrationState'): '''
  radio::network::RegStateResult state;
  const auto error=readRegistration(state);
  if (response) response->getVoiceRegistrationStateResponse(info(serial,error),state);
  // shortcut: refresh signal with registration polls until NAS indications are handled.
  radio::network::SignalStrength signal;
  if (error==radio::RadioError::NONE && indication && readSignal(signal)==radio::RadioError::NONE)
    indication->currentSignalStrength(radio::RadioIndicationType::UNSOLICITED,signal);''',
 ('network','getDataRegistrationState'): '''
  radio::network::RegStateResult state;
  const auto error=readRegistration(state);
  if (response) response->getDataRegistrationStateResponse(info(serial,error),state);''',
 ('config','setPreferredDataModem'): '  if (response) response->setPreferredDataModemResponse(info(serial, modemId==0 ? radio::RadioError::NONE : radio::RadioError::INVALID_ARGUMENTS));',
 ('config','setNumOfLiveModems'): '  if (response) response->setNumOfLiveModemsResponse(info(serial, numOfLiveModems==1 ? radio::RadioError::NONE : radio::RadioError::INVALID_ARGUMENTS));',
 ('modem','getBasebandVersion'): '''
  const auto version=backend.revision();
  if (response) response->getBasebandVersionResponse(info(serial, version.empty() ? radio::RadioError::RADIO_NOT_AVAILABLE : radio::RadioError::NONE), version);''',
 ('modem','getModemStackStatus'): '''
  const bool running=backend.state()!=radio::modem::RadioState::UNAVAILABLE;
  if (response) response->getModemStackStatusResponse(info(serial, radio::RadioError::NONE), running);''',
 ('modem','setRadioPower'): '''
  const auto result=backend.query(powerOn ? "AT+CFUN=1" : "AT+CFUN=4");
  const bool success=result.find("\\nOK\\r")!=std::string::npos;
  if (response) response->setRadioPowerResponse(info(serial, success ? radio::RadioError::NONE : radio::RadioError::MODEM_ERR));
  if (success && indication) indication->radioStateChanged(radio::RadioIndicationType::UNSOLICITED, backend.state());''',
 ('config','getNumOfLiveModems'): '  if (response) response->getNumOfLiveModemsResponse(info(serial, radio::RadioError::NONE), 1);',
 ('config','getPhoneCapability'): '''
  radio::config::PhoneCapability cap;
  cap.logicalModemIds={0};
  if (response) response->getPhoneCapabilityResponse(info(serial, radio::RadioError::NONE), cap);''',
 ('config','getHalDeviceCapabilities'): '  if (response) response->getHalDeviceCapabilitiesResponse(info(serial, radio::RadioError::NONE), true);',
 ('config','getSimSlotsStatus'): '''
  radio::sim::CardStatus card;
  const auto error=readCard(card);
  radio::config::SimSlotStatus slot;
  slot.cardState=card.cardState;
  radio::config::SimPortInfo port;
  port.logicalSlotId=0;
  port.portActive=true;
  slot.portInfo={port};
  if (response) response->getSimSlotsStatusResponse(info(serial,error), {slot});''',
 ('sim','getIccCardStatus'): '''
  radio::sim::CardStatus card;
  const auto error=readCard(card);
  if (response) response->getIccCardStatusResponse(info(serial,error),card);''',
}
