std = "lua51"
max_line_length = 140
-- Callbacks keep the client's argument list, and every file opens with `local ADDON, ns = ...`.
ignore = { "212", "211/ADDON" }
globals = {
    "EasyWarCratesDB", "SLASH_EASYWARCRATES1", "SLASH_EASYWARCRATES2", "SlashCmdList", "StaticPopupDialogs",
}
read_globals = {
    string = { fields = { "join" } },
    "C_AddOns", "C_ChatInfo", "C_CurrencyInfo", "C_Map", "C_SuperTrack", "C_Timer", "C_VignetteInfo", 
    "CANCEL", "Constants", "CreateFrame", "CreateSettingsButtonInitializer", 
    "CreateSettingsListSectionHeaderInitializer", "Enum", "GameTooltip", "GameTooltip_Hide", 
    "GetAddOnMetadata", "GetLocale", "GetNumGroupMembers", "GetNumSubgroupMembers", 
    "GetRaidRosterInfo", "GetServerTime", "GetTime", "IsInGroup", "IsInInstance", "IsInRaid", 
    "issecretvalue", "IsShiftKeyDown", "LibStub", "NO", "OKAY", "SendChatMessage", "Settings", 
    "StaticPopup_Show", "tinsert", "tostringall", "UiMapPoint", "UIParent", "UISpecialFrames", 
    "UnitExists", "UnitFactionGroup", "UnitGUID", "UnitInParty", "UnitInRaid", "UnitIsGroupAssistant", 
    "UnitIsGroupLeader", "UnitName", "UnitPosition", "YES"
}
