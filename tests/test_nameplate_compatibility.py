from pathlib import Path
import unittest
from lupa.lua51 import LuaRuntime as Lua51
from lupa.luajit21 import LuaRuntime as LuaJIT
SOURCE=Path(__file__).resolve().parents[1]/'ElvUI_ProjectZidras/Modules/Nameplates/Nameplates.lua'
HOST=r'''
table.wipe=function(t)for k in pairs(t)do t[k]=nil end end
units={};members={};delays={};plates={};writes={};calls=0
function UnitExists(unit)return units[unit]~=nil end
function UnitName(unit)return units[unit]and units[unit].name end
function UnitGUID(unit)return units[unit]and units[unit].guid end
function SetCVar(name,value)writes[name]=value end
function CreateFrame()return{RegisterEvent=function()end,SetScript=function()end}end
function hooksecurefunc(object,key,callback)local native=assert(object[key],key);object[key]=function(...)local result=native(...);callback(...);return result end end
NP={GUIDList={},VisiblePlates={},CreatedPlates={},UnitByName={},ENEMY_PLAYER={},ENEMY_NPC={},FRIENDLY_PLAYER={},FRIENDLY_NPC={}}
function NP:GetUnitTypeFromUnit(unit)return unit:match('pet')and'ENEMY_NPC'or'ENEMY_PLAYER'end
function NP:SetCVars()for i=1,9 do SetCVar('native'..i,i)end;SetCVar('showVKeyCastbar','0')end
function NP:Configure_CastBar()end
function NP:OnCreated()end
function NP:GetUnitInfo()return true,'ENEMY_PLAYER'end
function NP:UnitClass()return'MAGE'end
function NP:Update_HealthColor()calls=calls+1 end
function NP:Update_Name()calls=calls+1 end
function NP:StyleFilterUpdate()calls=calls+1 end
function NP:ForEachVisiblePlate()calls=calls+1 end
ZNP={GetName=function()return'ZNP'end}
PZ={NamePlates=ZNP};E={NamePlates=NP,Libs={},db={pz={nameplates={hdClient={hdNameplates=true},tags={guid={enable=false},unit={enable=false},title={enable=false},displayTarget={enable=false}}}}}}
function E:Delay(_,callback)delays[#delays+1]=callback end
function E:RegisterModule()end
T={UnitIterator=function()local i=0;return function()i=i+1;local record=members[i];if record then return record.unit,record.owner end end end}
C_NamePlate={GetNamePlateForUnit=function(unit)return plates[unit]end}
function flush()local pending=delays;delays={};for _,callback in ipairs(pending)do callback()end end
'''
def game(rt):
 v=rt(unpack_returned_tuples=True);v.execute(HOST)
 v.execute(SOURCE.read_text('utf-8-sig'),'ElvUI_ProjectZidras',v.eval('{PZ,T,E,{},{},{},{}}'))
 v.execute('''
 function ZNP:Configure_CastBar()end;function ZNP:Update_CastBar()end
 function ZNP:Construct_tagGUID()return{SetText=function()end}end
 function ZNP:Construct_tagUnit()return{SetText=function()end}end
 function ZNP:Configure_tagGUID()end;function ZNP:Configure_tagUnit()end
 ''')
 return v
class NameplateCompatibility(unittest.TestCase):
 def test_all_six_cache_writes_match_native_named_record_contract(self):
  for engine in [Lua51,LuaJIT]:
   with self.subTest(engine=engine):
    v=game(engine);v.execute('''
     units={arena1={name='Arena',guid='a'},arenapet1={name='Pet',guid='p'},party1={name='Peer',guid='g'},partypet1={name='PeerPet',guid='q'},boss1={name='Boss',guid='b'}}
     members={{unit='party1'},{unit='partypet1',owner='party1'}}
     NP:CacheArenaUnits();NP:CacheGroupUnits();NP:CacheGroupPetUnits();ZNP:CacheBossUnits()
     for _,guid in ipairs({'a','p','g','q','b'})do local record=assert(NP.GUIDList[guid]);assert(record.name and record.unitType and record[1]==nil)end
     units.arena2={name='Incomplete'};NP:CacheArenaUnits();assert(NP.GUIDList[nil]==nil)
    ''')
 def test_hd_posthook_preserves_all_native_cvars_and_is_idempotent(self):
  for engine in [Lua51,LuaJIT]:
   with self.subTest(engine=engine):
    v=game(engine);v.execute('''
     ZNP:CastBarHD();local hooked=NP.SetCVars;ZNP:CastBarHD();assert(NP.SetCVars==hooked)
     NP:SetCVars();for i=1,9 do assert(writes['native'..i]==i)end;assert(writes.showVKeyCastbar=='1')
     E.db.pz.nameplates.hdClient.hdNameplates=false;NP:SetCVars();assert(writes.showVKeyCastbar=='0')
    ''')
 def test_delayed_unit_add_rejects_stale_identity_and_handles_missing_lai(self):
  for engine in [Lua51,LuaJIT]:
   with self.subTest(engine=engine):
    v=game(engine);v.execute('''
     ZNP:NAME_PLATE_UNIT_ADDED('event','nameplate1');assert(#delays==0)
     units.nameplate1={name='Enemy',guid='x'};local frame={};local plate={UnitFrame=frame};plates.nameplate1=plate
     ZNP:NAME_PLATE_UNIT_ADDED('event','nameplate1');units.nameplate1.guid='y';flush();assert(not frame.guid and calls==0)
     units.nameplate1.guid='x';ZNP:NAME_PLATE_UNIT_ADDED('event','nameplate1');ZNP:NAME_PLATE_UNIT_REMOVED('event','nameplate1');flush();assert(not frame.guid and calls==0)
     ZNP:NAME_PLATE_UNIT_ADDED('event','nameplate1');plates.nameplate1={UnitFrame={}};flush();assert(not frame.guid and calls==0)
     plates.nameplate1=plate;ZNP:NAME_PLATE_UNIT_ADDED('event','nameplate1');flush();assert(frame.guid=='x'and frame.unit=='nameplate1'and calls==4)
     E.Libs.LAI={frame={UNIT_AURA=function()error('optional provider failed')end}}
     ZNP:NAME_PLATE_UNIT_ADDED('event','nameplate1');flush();assert(calls==8)
    ''')
if __name__=='__main__':unittest.main()
