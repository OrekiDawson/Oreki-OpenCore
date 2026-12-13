DefinitionBlock ("", "SSDT", 2, "OREKI", "RTXOFF", 0x00000001)
{
    External (_SB_.PCI0.GPP0.X161, DeviceObj)
    External (_SB_.PCI0.GPP0.VGA_, DeviceObj)

    Method (RDIS, 1, NotSerialized)
    {
        If (LNot (_OSI ("Darwin"))) { Return (Buffer (One) { Zero }) }
        If (LEqual (Arg0, Zero)) { Return (Buffer (One) { 0x03 }) }
        Return (Package ()
        {
            "class-code", Buffer (0x04) { 0xFF, 0xFF, 0xFF, 0xFF },
            "device-id", Buffer (0x04) { 0xFF, 0xFF, 0xFF, 0xFF }
        })
    }

    Scope (\_SB.PCI0.GPP0.X161)
    {
        Method (_DSM, 4, NotSerialized) { Return (RDIS (Arg2)) }
    }

    Scope (\_SB.PCI0.GPP0.VGA)
    {
        Method (_DSM, 4, NotSerialized) { Return (RDIS (Arg2)) }
    }
}
