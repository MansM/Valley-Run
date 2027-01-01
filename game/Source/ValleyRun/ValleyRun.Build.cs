using UnrealBuildTool;
public class ValleyRun : ModuleRules
{
	public ValleyRun(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "Json", "RenderCore", "RHI", "Slate", "SlateCore", "ApplicationCore", "ProceduralMeshComponent" });
		PublicIncludePaths.Add(ModuleDirectory);
		if (Target.Platform == UnrealTargetPlatform.Win64) PublicSystemLibraries.AddRange(new string[] { "dinput8.lib", "dxguid.lib" });          // flight sticks, throttles and pedals: VRSticks
	}
}
