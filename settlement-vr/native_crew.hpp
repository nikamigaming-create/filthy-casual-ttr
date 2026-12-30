// Included by the settlement bridge, on the native game thread.
Arrays* crewArrays{};
Script *freeMode{}, *freeCatalog{};
Script *crewList{}, *crewName{}, *crewJob{}, *crewOrder{};
// Wasteland Forts v16 slot order. Native assignment still checks the actual
// building, vacancy and resident state before moving any job item.
constexpr const char* crewJobs[]{
 "Market 1","Market 2","Market 3","Market 4","Market 5","Market 6","Market 7","Market 8","Market 9","Market 10",
 "Farm 1","Farm 2","Farm 3","Farm 4","Farm 5","Pasture 1","Pasture 2","Pasture 3","Pasture 4","Pasture 5",
 "Lumber Mill 1","Lumber Mill 2","Stone Mine","Gold Mine","Silver Mine","Workshop","Academy","Clinic","Power Plant","Tavern"
};

void prepareCrew(){
 crewList=scripts->compile(R"(
int index
int total
ref resident
array_var roster
begin function {}
 let roster := ar_Construct Array
 let total := ListGetCount aaaWFSettlerRefs
 while index < total
  let resident := ListGetNthForm aaaWFSettlerRefs index
  if resident && resident.GetDisabled == 0 && resident.GetDead == 0 && resident.GetInCell aaaDummyCell == 0 && resident.GetItemCount aaaSandBoxShelterFlagsList > 0
   ar_Append roster resident
  endif
  let index := index + 1
 loop
 let index := 0
 let total := aaaSettlementMapMarker.AuxVarSize "_FCCompanyGuards"
 while index < total
  let resident := aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" index
  if eval resident && (IsFormValid resident) && (resident.GetDead == 0) && (resident.GetDisabled == 0)
   ar_Append roster resident
  endif
  let index += 1
 loop
 SetFunctionValue roster
end
)");
 crewName=scripts->compile("ref resident\nbegin function {resident}\nSetFunctionValue (resident.LNGetName)\nend");
 crewJob=scripts->compile("ref resident\nbegin function {resident}\nSetFunctionValue (Call aaaWFDwellersJobFN resident)\nend");
 crewOrder=scripts->compile(R"(
ref resident
int action
int job
begin function {resident,action,job}
 SetFunctionValue 0
 if resident.GetDisabled || resident.GetDead || resident.GetInCell aaaDummyCell || resident.GetItemCount aaaSandBoxShelterFlagsList == 0
  return
 endif
 if action == 2
  resident.MoveTo player 60 60 0
 elseif action == 3
  resident.EvaluatePackage
 elseif action == 4
  SetFunctionValue (Call aaaWFDwellersAssignFN resident job)
  return
 endif
 SetFunctionValue 1
end
)");
 char note[100];
 sprintf_s(note,"Settler desk scripts: list=%d name=%d job=%d order=%d",!!crewList,!!crewName,!!crewJob,!!crewOrder);
 log(note);
}

template <typename T> Element crewValue(Script* script,T argument){
 Element value;scripts->call(script,nullptr,nullptr,&value,1,argument);return value;
}
void crewText(char* out,size_t cap,Element value,const char* fallback){
 strncpy_s(out,cap,value.type==3&&value.value.string&&*value.value.string ? value.value.string : fallback,_TRUNCATE);
 release(value);
}
bool crewAccess(int action,uint32_t id,unsigned offset,settlement_crew::Page& page){
 using namespace settlement_crew;
 if(!loaded||!available||!fc_feature_client::enabled("Workshop"))return false;
 if(action==ReadFreeBuild||action==ToggleFreeBuild){
  if(!freeMode||!freeCatalog)return false;
  auto state=crewValue(freeMode,int(action==ToggleFreeBuild));
  if(state.type!=1||state.value.number<0)return false;
  page={};strcpy_s(page.note,state.value.number?"ON":"OFF");
  return true;
 }
 if(action>=Directory&&action!=BeginGuardPost&&action!=ReleaseGuardPost)return companyAccess(action,id,offset,page);
 if(!crewArrays||!crewList||!crewName||!crewJob||!crewOrder)return false;
 page={};
 auto roster=call(crewList);
 const auto total=roster.type==4&&roster.value.array?crewArrays->size(roster.value.array):0;
 constexpr auto jobCount=std::size(crewJobs);
 std::vector<Element> residents(total);
 if(total&&!crewArrays->elements(roster.value.array,residents.data(),nullptr))return false;
 Form* selected=nullptr;
 for(unsigned i=0;i<total;++i)if(residents[i].type==2&&residents[i].value.form&&residents[i].value.form->id==id)selected=residents[i].value.form;
 auto probeModule=GetModuleHandleW(L"FilthyCasualEnclave.dll");
 using GuardPost = int(__cdecl*)(Form*,int);
 const auto post=probeModule?reinterpret_cast<GuardPost>(GetProcAddress(probeModule,"FC_CompanyGuardPost")):nullptr;
 if(action==BeginGuardPost || action==ReleaseGuardPost){
  if(!selected || !post || !post(selected,action==BeginGuardPost?1:2))return false;
  strcpy_s(page.note,action==BeginGuardPost?"X/Y select a guard. A posts and advances to the next free guard. B exits.":"The guard resumed fort duties.");
  return true;
 }
 if(action==Roster){
  page.total=total;
  for(unsigned i=offset;i<total&&page.count<Rows;++i){
   auto* resident=residents[i].type==2?residents[i].value.form:nullptr;if(!resident)continue;
   auto& row=page.rows[page.count++];row.id=resident->id;
   crewText(row.name,sizeof(row.name),crewValue(crewName,resident),"Settler");
   const int posted=post?post(resident,0):0;
   if(posted){strcpy_s(row.role,posted==2?"On guard post":"Fort guard");continue;}
   const auto status=crewValue(crewJob,resident);
   if(status.type==1&&status.value.number>=0&&status.value.number<jobCount)
    strcpy_s(row.role,crewJobs[unsigned(status.value.number)]);
   else strcpy_s(row.role,"Idle");
  }
  strcpy_s(page.note,total?"Select a settler for orders.":"Recruit at a Forts shelter to add residents.");
  return true;
 }
 if(!selected)return false;
 if(action==Jobs){
  page.total=jobCount;
  for(unsigned i=offset;i<jobCount&&page.count<Rows;++i){
   auto& row=page.rows[page.count++];row.id=i;
   strcpy_s(row.name,crewJobs[i]);strcpy_s(row.role,"ASSIGN");
  }
  strcpy_s(page.note,"Forts checks that the building can accept a worker.");
  return true;
 }
 if(action<CallOver||action>Assign||(action==Assign&&offset>=jobCount))return false;
 const auto menu=call(gameMenu);
 if(menu.type!=1||(menu.value.number!=0&&menu.value.number!=1002&&menu.value.number!=1003&&menu.value.number!=1023))return false;
 Element result;
 scripts->call(crewOrder,nullptr,nullptr,&result,3,selected,action,int(offset));
 const bool accepted=result.type==1&&result.value.number==1;
 strcpy_s(page.note,!accepted?"Forts declined the order. Check the building and its job offer.":
          action==Assign?"Job assigned.":action==CallOver?"Settler called over.":"Settler sent to work.");
 return true;
}
