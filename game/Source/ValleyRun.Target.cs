using UnrealBuildTool;
public class ValleyRunTarget : TargetRules
{
	public ValleyRunTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("ValleyRun");
	}
}
