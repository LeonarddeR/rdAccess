# RDAccess: Remote Desktop Accessibility for NVDA
# Copyright 2023 Leonard de Ruijter <alderuijter@gmail.com>
# License: GNU General Public License version 2.0 or later

import functools
import operator
import typing

import addonHandler
import config
import wx
from extensionPoints import Action
from gui import guiHelper, mainFrame, messageBox, nvdaControls
from gui.settingsDialogs import SettingsPanel

from .diagnostics import showDiagnosticsReport
from .rdPipeLogViewer import RdPipeLogViewer

if typing.TYPE_CHECKING:
	from ...lib import configuration, rdPipe
else:
	addon: addonHandler.Addon = addonHandler.getCodeAddon()
	configuration = addon.loadModule("lib.configuration")
	rdPipe = addon.loadModule("lib.rdPipe")

addonHandler.initTranslation()


class RemoteDesktopSettingsPanel(SettingsPanel):
	# Translators: The label for the NVDA Remote Desktop settings panel.
	title = _("Remote Desktop Accessibility")
	post_onSave = Action()

	def makeSettings(self, sizer: wx.BoxSizer):
		# NVDA's BoxSizerHelper types its parent as wx.Dialog, but a SettingsPanel (a wx.Panel)
		# is a valid parent - NVDA's own SettingsPanel.makeSettings passes self the same way.
		sizer_helper = guiHelper.BoxSizerHelper(self, sizer=sizer)  # ty: ignore[invalid-argument-type]
		# Translators: The label for a list of check boxes in RDAccess settings to set operating mode.
		operatingModeText = _("&Enable remote desktop accessibility for")
		operatingModeChoices = [i.displayString for i in configuration.OperatingMode]
		self.operatingModes = list(configuration.OperatingMode)
		self.operatingModeList = sizer_helper.addLabeledControl(
			operatingModeText,
			nvdaControls.CustomCheckListBox,
			choices=operatingModeChoices,
		)
		self.operatingModeList.CheckedItems = [
			n for n, e in enumerate(configuration.OperatingMode) if configuration.getOperatingMode() & e
		]
		self.operatingModeList.Select(0)
		self.operatingModeList.Bind(wx.EVT_CHECKLISTBOX, self.onoperatingModeChange)

		# Translators: The label for a setting in RDAccess settings to keep the caps lock key
		# in sync between the client and the server.
		synchronizeCapsLockText = _("S&ynchronize the caps lock key between client and server")
		self.synchronizeCapsLockCheckbox = sizer_helper.addItem(
			wx.CheckBox(self, label=synchronizeCapsLockText),
		)
		self.synchronizeCapsLockCheckbox.Value = configuration.getSynchronizeCapsLock()

		# Translators: This is the label for a group of options in the
		# Remote Desktop settings panel.
		serverGroupText = _("Server")
		serverGroupSizer = wx.StaticBoxSizer(wx.VERTICAL, self, label=serverGroupText)
		serverGroupBox = serverGroupSizer.GetStaticBox()
		serverGroup = guiHelper.BoxSizerHelper(self, sizer=serverGroupSizer)  # ty: ignore[invalid-argument-type]
		sizer_helper.addItem(serverGroup)

		# Translators: The label for a setting in RDAccess settings to let NVDA
		# activate remote speech whenever a remote session offers it.
		recoverRemoteSpeechText = _("&Automatically switch to remote speech when available")
		self.recoverRemoteSpeechCheckbox = serverGroup.addItem(
			wx.CheckBox(serverGroupBox, label=recoverRemoteSpeechText),
		)
		self.recoverRemoteSpeechCheckbox.Value = configuration.getRecoverRemoteSpeech()

		# Translators: This is the label for a group of options in the
		# Remote Desktop settings panel.
		clientGroupText = _("Client")
		clientGroupSizer = wx.StaticBoxSizer(wx.VERTICAL, self, label=clientGroupText)
		clientGroupBox = clientGroupSizer.GetStaticBox()
		clientGroup = guiHelper.BoxSizerHelper(self, sizer=clientGroupSizer)  # ty: ignore[invalid-argument-type]
		sizer_helper.addItem(clientGroup)

		# Translators: The label for a setting in RDAccess settings to enable
		# support for exchanging driver settings between the local and the remote system.
		driverSettingsManagementText = _("&Allow remote system to control driver settings")
		self.driverSettingsManagementCheckbox = clientGroup.addItem(
			wx.CheckBox(clientGroupBox, label=driverSettingsManagementText),
		)
		self.driverSettingsManagementCheckbox.Value = configuration.getDriverSettingsManagement()

		# Translators: The label for a setting in RDAccess settings to enable
		# persistent registration of RD Pipe to the Windows registry.
		persistentRegistrationText = _("&Persist client support when exiting NVDA")
		self.persistentRegistrationCheckbox = clientGroup.addItem(
			wx.CheckBox(clientGroupBox, label=persistentRegistrationText),
		)
		self.persistentRegistrationCheckbox.Value = configuration.getPersistentRegistration()

		# Translators: The label for a setting in RDAccess settings to enable
		# registration of RD Pipe to the Windows registry for remote desktop support.
		remoteDesktopSupportText = _("Enable default &Remote Desktop support")
		self.remoteDesktopSupportCheckbox = clientGroup.addItem(
			wx.CheckBox(clientGroupBox, label=remoteDesktopSupportText),
		)
		self.remoteDesktopSupportCheckbox.Value = configuration.getRemoteDesktopSupport()

		# Translators: The label for a setting in RDAccess settings to enable
		# registration of RD Pipe to the Windows registry for Citrix support.
		citrixSupportText = _("Enable &Citrix Workspace support")
		self.citrixSupportCheckbox = clientGroup.addItem(wx.CheckBox(clientGroupBox, label=citrixSupportText))
		self.citrixSupportCheckbox.Value = configuration.getCitrixSupport()

		# Translators: The label for a combobox in RDAccess settings to control connection notifications.
		connectionNotificationsLabelText = _("&Notify of connection changes with")
		connectionNotificationsChoices = [
			mode.displayString for mode in configuration.ConnectionNotifications
		]
		self.connectionNotificationsList = clientGroup.addLabeledControl(
			connectionNotificationsLabelText,
			wx.Choice,
			choices=connectionNotificationsChoices,
		)
		self.connectionNotificationsList.Selection = configuration.getConnectionNotifications()

		# Translators: The label for a spin control in RDAccess settings to set the
		# pitch change percentage applied to incoming remote speech.
		incomingSpeechPitchChangeLabelText = _("Incoming speech &pitch change percentage")
		self.incomingSpeechPitchChangeSpinCtrl = clientGroup.addLabeledControl(
			incomingSpeechPitchChangeLabelText,
			nvdaControls.SelectOnFocusSpinCtrl,
			min=-100,
			max=100,
			initial=configuration.getIncomingSpeechPitchChange(),
		)

		# Translators: The label for a combobox in RDAccess settings to let incoming remote speech
		# follow the speech mode of NVDA on the client.
		followSpeechModeLabelText = _("Incoming speech &follows local speech mode")
		followSpeechModeChoices = [mode.displayString for mode in configuration.FollowSpeechMode]
		self.followSpeechModeList = clientGroup.addLabeledControl(
			followSpeechModeLabelText,
			wx.Choice,
			choices=followSpeechModeChoices,
		)
		self.followSpeechModeList.Selection = configuration.getFollowSpeechMode()

		# Translators: The label for a combobox in RDAccess settings to control RdPIpe log level.
		rdPipeLogLevelLabelText = _("&RdPipe log level")
		rdPipeLogLevelChoices = [level.displayString for level in rdPipe.RdPipeLogLevel]
		self.rdPipeLogLevelList = clientGroup.addLabeledControl(
			rdPipeLogLevelLabelText,
			wx.Choice,
			choices=rdPipeLogLevelChoices,
		)
		self.rdPipeLogLevelList.Selection = rdPipe.getRdPipeLogLevel()

		# Translators: The label for a button in RDAccess settings to open the rdPipe Log
		label = _("Open RdPipe Log...")
		self.openRdPipeLogButton = clientGroup.addItem(wx.Button(clientGroupBox, label=label))
		self.openRdPipeLogButton.Bind(wx.EVT_BUTTON, self.showRdPipeLogViewer)

		# Translators: The label for a button in RDAccess settings to open a diagnostics report.
		label = _("Open diagnostics report...")
		self.openDiagnosticsButton = sizer_helper.addItem(wx.Button(self, label=label))
		self.openDiagnosticsButton.Bind(wx.EVT_BUTTON, showDiagnosticsReport)

		self.onoperatingModeChange()

	def onoperatingModeChange(self, evt: wx.CommandEvent | None = None):
		if evt:
			evt.Skip()
		isClient = self.operatingModeList.IsChecked(
			self.operatingModes.index(configuration.OperatingMode.CLIENT),
		)
		self.driverSettingsManagementCheckbox.Enable(isClient)
		self.persistentRegistrationCheckbox.Enable(isClient and config.isInstalledCopy())
		self.remoteDesktopSupportCheckbox.Enable(isClient)
		self.citrixSupportCheckbox.Enable(isClient and rdPipe.isCitrixSupported())
		self.connectionNotificationsList.Enable(isClient)
		self.incomingSpeechPitchChangeSpinCtrl.Enable(isClient)
		self.followSpeechModeList.Enable(isClient)
		self.rdPipeLogLevelList.Enable(self.persistentRegistrationCheckbox.IsEnabled())
		self.openRdPipeLogButton.Enable(isClient and rdPipe.logFileExists())
		self.recoverRemoteSpeechCheckbox.Enable(
			self.operatingModeList.IsChecked(self.operatingModes.index(configuration.OperatingMode.SERVER)),
		)

	def isValid(self):
		if not self.operatingModeList.CheckedItems:
			messageBox(
				# Translators: Message to report wrong configuration of operating mode.
				_(
					"You need to enable remote destkop accessibility support for at least "
					"incoming or outgoing connections.",
				),
				# Translators: The title of the message box
				_("Error"),
				wx.OK | wx.ICON_ERROR,
				self,
			)
			return False
		return super().isValid()

	def onSave(self):
		assert config.conf is not None
		operatingMode: configuration.OperatingMode = functools.reduce(
			operator.or_,
			(self.operatingModes[i] for i in self.operatingModeList.CheckedItems),
		)
		config.conf[configuration.CONFIG_SECTION_NAME][configuration.SettingName.OPERATING_MODE] = int(
			operatingMode,
		)
		config.conf[configuration.CONFIG_SECTION_NAME][configuration.SettingName.RECOVER_REMOTE_SPEECH] = (
			self.recoverRemoteSpeechCheckbox.IsChecked()
		)
		isClient = self.operatingModeList.IsChecked(
			self.operatingModes.index(configuration.OperatingMode.CLIENT),
		)
		config.conf[configuration.CONFIG_SECTION_NAME][
			configuration.SettingName.DRIVER_SETTINGS_MANAGEMENT
		] = self.driverSettingsManagementCheckbox.IsChecked()
		config.conf[configuration.CONFIG_SECTION_NAME][configuration.SettingName.PERSISTENT_REGISTRATION] = (
			self.persistentRegistrationCheckbox.IsChecked() and isClient
		)
		config.conf[configuration.CONFIG_SECTION_NAME][configuration.SettingName.REMOTE_DESKTOP] = (
			self.remoteDesktopSupportCheckbox.IsChecked()
		)
		config.conf[configuration.CONFIG_SECTION_NAME][configuration.SettingName.CITRIX] = (
			self.citrixSupportCheckbox.IsChecked() and rdPipe.isCitrixSupported()
		)
		config.conf[configuration.CONFIG_SECTION_NAME][configuration.SettingName.CONNECTION_NOTIFICATIONS] = (
			self.connectionNotificationsList.Selection
		)
		config.conf[configuration.CONFIG_SECTION_NAME][
			configuration.SettingName.INCOMING_SPEECH_PITCH_CHANGE
		] = self.incomingSpeechPitchChangeSpinCtrl.GetValue()
		config.conf[configuration.CONFIG_SECTION_NAME][configuration.SettingName.FOLLOW_SPEECH_MODE] = (
			self.followSpeechModeList.Selection
		)
		config.conf[configuration.CONFIG_SECTION_NAME][configuration.SettingName.SYNCHRONIZE_CAPS_LOCK] = (
			self.synchronizeCapsLockCheckbox.IsChecked()
		)
		self.post_onSave.notify()
		if self.rdPipeLogLevelList.IsEnabled():
			rdPipe.setRdPipeLogLevel(rdPipe.RdPipeLogLevel(self.rdPipeLogLevelList.Selection))

	def showRdPipeLogViewer(self, evt: wx.CommandEvent | None = None):
		if evt:
			evt.Skip()
		logViewer = RdPipeLogViewer(mainFrame)
		logViewer.Raise()
		logViewer.Maximize()
		logViewer.Show()
