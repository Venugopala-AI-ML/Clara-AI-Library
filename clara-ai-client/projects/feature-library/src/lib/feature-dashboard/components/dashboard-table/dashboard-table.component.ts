import { Component, ViewChild, OnInit, ViewEncapsulation, Input, Output, EventEmitter, OnChanges, SimpleChanges, TemplateRef } from '@angular/core';
import { Table } from 'primeng/table';
import { DashboardService } from '../../services/dashboard.service';
import { NameValue, ToasterService } from '@kpmgclara-aichat-lib/design-library';
import { ColumnModel } from '../../../shared/models/dashboard.model';
import { Store } from '@ngrx/store';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';
import { selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';
import { CommunicationHubService } from '@kpmgclara-aichat-lib/aichat-communication-hub';
import { DatePipe } from '@angular/common';



@Component({
  selector: 'lib-dashboard-table',
  templateUrl: './dashboard-table.component.html',
  styleUrl: './dashboard-table.component.scss',
  providers: [DatePipe]
})

export class DashboardTableComponent implements OnInit {
  toaster: any = {};
  openToast: boolean = false;
  runIdToBeDeleted: string = '';
  translateData$: any;

  constructor(private dashboardService: DashboardService, private toasterService: ToasterService, private store: Store, private claraAiTranslatePipe: ClaraAiTranslatePipe, private communicationHub: CommunicationHubService, private datePipe: DatePipe) {
  }

  @Input() agentId: string = '';
  @Input() runId: string = '';
  @Input() folderId: string = '';
  @Input() folderName: string = '';
  @Output() createNewRun: EventEmitter<any> = new EventEmitter<string>();
  @Output() runClick: EventEmitter<any> = new EventEmitter<string>();


  showDeleteModal: boolean = false;
  alldetail: any[] = [];
  dashboardTableDetail: any[] = [];
  summaryError: number = 0;
  summaryProcessing: number = 0;
  summaryReviewReady: number = 0;
  summaryCompleted: number = 0;
  nameOptions: { label: string; value: string; }[] = [];
  timeList: any[] = [];
  activityData: number = 0;
  showLoadingSpinner: boolean = false;
  statusFilterOptions = [{ 'label': "In Progress", 'value': "In Queue" },
  { 'label': "Aborted", 'value': "Aborted" },
  { 'label': "Completed", 'value': "Completed" }
  ];

  @ViewChild('dt') table: Table | undefined;
  @ViewChild('tablebody', { static: true }) tablebody!: TemplateRef<any>;

  dashboardText: any = {};
  tabs: NameValue[] = [];
  selectedTab: NameValue = new NameValue();

  columnData: ColumnModel[] = new Array<ColumnModel>();


  ngOnInit(): void {
    this.communicationHubInitialize();
    this.translateData$ = this.store.select(selectTranslation);
    this.translateData$.subscribe((data: any) => {
      this.initializeDashboard(data);
      
      // this.getmyCurrentStatus();
   });
  }

  communicationHubInitialize() {
    this.communicationHub.communicationSubject$.subscribe({
      next: (msg: any) => {
        if (msg?.target === 'folder-agent-library') {
          this.agentId = msg?.data?.agentId;
          this.folderName = msg?.data?.folderName;
          this.folderId = msg?.data?.folderId;
        }
      }
    });
  }

  initializeDashboard(data: any): void {
    this.dashboardText = this.claraAiTranslatePipe.transform('dashboardText', data);
    this.initializeColumnData();
    if(this.tabs.length==0|| this.tabs[0].name==undefined){
    this.initializeTabs();
    this.filterActivity({ name: this.dashboardText.week, value: '7', selected: true });
    }else{
      this.translateTabs();
    }
  }

  initializeTabs(): void {
    this.tabs = [
      { name: this.dashboardText.today, value: '1', selected: false },
      { name: this.dashboardText.week, value: '7', selected: true},
      { name: this.dashboardText.month, value: '30', selected: false },
      { name: this.dashboardText.all, value: '0', selected: false }
      // Add more tabs as needed
    ];
    this.selectedTab = this.tabs[0];
  }

  translateTabs(){
    let temp=[
      { name: this.dashboardText.today, value: '1', selected: false },
      { name: this.dashboardText.week, value: '7', selected: false},
      { name: this.dashboardText.month, value: '30', selected: false },
      { name: this.dashboardText.all, value: '0', selected: false }
    ]
   for(var i=0;i<this.tabs.length;i++){
    this.tabs[i].name=temp[i].name
   }
  }

  initializeColumnData(): void {
    this.columnData = [
      { title: this.dashboardText.runName, filter: true, key: 'name' },
      { title: this.dashboardText.agent, filter: true, key: 'Application' },
      { title: this.dashboardText.engagement, filter: true, key: 'Engagement' },
      { title: this.dashboardText.stage, filter: true, key: 'Stage' },
      { title: this.dashboardText.createdAt, filter: true, key: 'CreatedAt' },
      { title: this.dashboardText.status, filter: true, key: 'StatusName' },
      { title: '', filter: false, key: 'RetryCount' },
      { title: this.dashboardText.verified, filter: true, key: 'Verified' },
      { title: this.dashboardText.actions, filter: false, key: 'Action' },
    ];
  }


  processTableData() {
    let temp: any = [];
    this.calculateSummaryCounts(this.alldetail);
    this.alldetail?.forEach((element: any) => {
      // element.StepsCompleted = element.StepsCompleted ? element.StepsCompleted : 0;
      // element.TotalSteps = element.TotalSteps ? element.TotalSteps : 1;
      // element.progressPercent = `${Math.ceil((element.StepsCompleted / element.TotalSteps) * 100)}%`;
      // element.progressLabel = element.TotalSteps == 1 ? 'Process not started yet' : `${element.StepsCompleted}/${element.TotalSteps} steps completed`
      temp.push(
        {
          'name': element.RequestName,
          'Application': element.Agent,
          "StatusName": element?.StatusName,
          "Engagement": element.EngagementID ? element.EngagementID : element.EngagementName,
          "CreatedAt": element.CreatedAt,
          'id': element.RequestId,
          "Stage": element.StageName,
          "Verified": element.Verified,
          "ExecutionTime": element.ExecutionTime,
          "RetryCount": element.RetryCount ? element.RetryCount : 0,
          "AgentId":element.AgentId?element.AgentId:0,
        });
    });
    this.dashboardTableDetail = temp;
    this.updateFilters();
    // this.filterActivity({ name: 'Today', value: '1', selected: true });
  }

  updateFilters() {
    this.initializeColumnData();
    // This method is responsible for disabling column filters if no data is available under that column
    this.columnData.forEach((column) => {
      // Check if the column key exists in the item and if all values are empty or null
      let isColumnEmpty = this.dashboardTableDetail.every(item => !item[column.key as keyof typeof item]);
      if(!column.filter)
      {
        isColumnEmpty = true; // If the column is not filterable, treat it as empty
      }
      // If the column is empty, set filter to false; otherwise, set it to true
      column.filter = isColumnEmpty ? false : true;
    });
  }

  getmyCurrentStatus() {
    this.showLoadingSpinner = true;
    const dateFilter = this.selectedTab.value === '1' ? 'today' : this.selectedTab.value === '7' ? 'week' : this.selectedTab.value === '30' ? 'month' : 'all';
    const fromDate = this.getDateRange(dateFilter).fromDate;
    const toDate = this.getDateRange(dateFilter).toDate;

    this.dashboardService.getDashboardTable('ActivityDashboard', fromDate, toDate, this.agentId, this.runId, this.folderId).subscribe({
      next: (response) => {
        this.showLoadingSpinner = false;
        this.alldetail = response.map((item: any) => ({
          ...item,
          CreatedAt: this.datePipe.transform(item.CreatedAt, 'MM/dd/yy, h:mm a')
        }));
        this.processTableData();
      },
      error: (error) => {
        this.showLoadingSpinner = false;
      },
      complete: () => {

      }
    }
    );



  }

  getDateRange(dateFilter: string): { fromDate: string; toDate: string } {
    // This method returns the date range based on the selected filter (today, week, month)
    let fromDate: string;
    let toDate: string;
    const today = new Date();
    const year = today.getFullYear();
    const month = today.getMonth();

    switch (dateFilter) {
      case 'today':
        fromDate = this.formatDate(today);
        toDate = this.formatDate(today);
        break;
      case 'week':
        const startOfWeek = new Date(today);
        startOfWeek.setDate(today.getDate() - 6);
        fromDate = this.formatDate(startOfWeek);
        toDate = this.formatDate(today);
        break;
      case 'month':
        const startOfMonth = new Date();
        startOfMonth.setDate(today.getDate() - 30)
        const endOfMonth = new Date();
        fromDate = this.formatDate(startOfMonth);
        toDate = this.formatDate(endOfMonth);
        break;
      case 'all':
        const startOfAll = new Date();
        startOfAll.setDate(today.getDate() - 90) // past 90 days data
        const endOfAll = new Date();
        fromDate = this.formatDate(startOfAll);
        toDate = this.formatDate(endOfAll);
        break;
      default:
        fromDate = this.formatDate(today);
        toDate = this.formatDate(today);
        break;
    }

    return { fromDate, toDate };
  }

  formatDate(date: Date): string {
    const year = date.getFullYear();
    const month = ('0' + (date.getMonth() + 1)).slice(-2);
    const day = ('0' + date.getDate()).slice(-2);
    return `${year}-${month}-${day}`;
  }




  applyStatusFilter(selectedValues: any[]) {
    this.table?.filter(selectedValues, 'StatusName', 'in');
  }
  applyMultiFilter(selectedValues: any[]) {
    this.table?.filter(selectedValues, 'name', 'in');
  }
  applyGlobalFilter(data?: any) {
    this.table?.filter(data, 'global', 'contains')
  }

  onFilterDataChange(filterdData: any) {
    this.calculateSummaryCounts(filterdData);
  }



  calculateSummaryCounts(currentTableData: any) {
    this.summaryError = 0;
    this.summaryProcessing = 0;
    this.summaryReviewReady = 0;
    this.summaryCompleted = 0;

    currentTableData.forEach((element: any) => {
      // Use a fallback mechanism to check both StageName and Stage
      const stage = (element.StageName || element.Stage || '').toLowerCase();

      if (stage === 'completed') {
        this.summaryCompleted++;
      } else if (stage === 'in queue' || stage === 'processing' || stage === 'initiate') {
        this.summaryProcessing++;
      } else if (stage === 'aborted' || stage === 'failed' || stage === 'error') {
        this.summaryError++;
      } else if (stage === 'review') {
        this.summaryReviewReady++;
      }
    });
  }






  filterActivity(duration: NameValue) {
    this.selectedTab = this.tabs.find(tab => tab.value === duration.value) || this.selectedTab;
    this.getmyCurrentStatus();
  }

  downloadActivity(id: string) {
    this.showLoadingSpinner = true;
    const engagementDetail = this.alldetail.find(item => item.RequestId === id);
    const engagementName = engagementDetail.EngagementName;
    const requestName = engagementDetail.RequestName;
    const timestamp = this.datePipe.transform(new Date(), 'yyyyMMdd_HHmmss');
    this.dashboardService.downloadDashboardfile(id).subscribe({
      next: (response) => {
        try {
          console.log('Response:', response);
          const blob = new Blob([response], { type: 'application/zip' });
          const url = window.URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = `${requestName}_${timestamp}.zip`;
          a.click();
          window.URL.revokeObjectURL(url); // Clean up the URL object
        } catch (error) {
          console.error('Error creating Blob:', error);
        } finally {
          this.showLoadingSpinner = false;
        }
      },
      error: (error) => {
        console.error('Error:', error);
        this.showLoadingSpinner = false;
      },
      complete: () => {
        console.log('Download complete');
        this.showLoadingSpinner = false;
      }
    });
  }

  onDeleteActivity(id: string) {
    this.showDeleteModal = true;
    this.runIdToBeDeleted = id;
  }
  onDeleteModalClose() {
    this.showDeleteModal = false;
  }

  deleteActivity() {
    this.showLoadingSpinner = true;
    this.dashboardService.deleteRuns('ActivityDashboard/AgentRuns', [this.runIdToBeDeleted]).subscribe({
      next: (response) => {
        this.showLoadingSpinner = false;
        this.getmyCurrentStatus();
        this.onDeleteModalClose();
      },
      error: (error) => {
        this.showLoadingSpinner = false;
      },
      complete: () => {
        this.showLoadingSpinner = false;
      }
    });
  }

  onClearAllCompleted() {
    const completedRunIds = this.alldetail.filter(item => item.StageName.toLowerCase() === 'completed' && item.StatusName.toLowerCase() === 'completed').map(item => item.RequestId);

    if (completedRunIds.length !== 0) {
      this.showLoadingSpinner = true;
      this.dashboardService.deleteRuns('ActivityDashboard/AgentRuns', completedRunIds).subscribe({
        next: (response) => {
          this.showLoadingSpinner = false;
          if (response.Success === false) {
            this.showToaster('error', response.Message);
          } else {
            this.getmyCurrentStatus();
          }
        },
        error: (error) => {
          this.showLoadingSpinner = false;
        },
        complete: () => {
          this.showLoadingSpinner = false;
        }
      });

    } else {
      this.showToaster('error', this.dashboardText.noCompletedRuns);
    }


  }

  getProgressiveState(status: string): number {
    switch (status.toLowerCase()) {
      case 'initiate':
        return 1;
      case 'processing':
      case 'review':
        return 2;
      case 'completed':
        return 3;
      default:
        return 0;
    }
  }

  onCreateRun() {
    this.createNewRun.emit(this.agentId);
  }
  onProductClick(product: any) {
    console.log(product);
    this.runClick.emit(product);
  }

  isStatusFailed(status: string): boolean {
    return status.toLowerCase() === 'failed' || status.toLowerCase() === 'aborted' || status.toLowerCase() === 'error';
  }

  isStatusWaiting(status: string): boolean {
    return status.toLowerCase() === 'waiting' || status.toLowerCase() === 'in progress';
  }

  isProcessCompleted(process: any): boolean {
    return process.Stage.toLowerCase() === 'completed' && process.StatusName.toLowerCase() === 'completed';
  }
  isVerifiedIncomplete(status: string): boolean {
    return status.toLowerCase() === 'incomplete' || status.toLowerCase() === 'incompleted' || status.toLowerCase() === 'not verified';
  }
  isVerifiedComplete(status: string): boolean {
    return status.toLowerCase() === 'verified' || status.toLowerCase() === 'completed' || status.toLowerCase() === 'complete' || status.toLowerCase() === 'success';
  }
  isVerifiedNotApplicable(status: string): boolean {
    return status.toLowerCase() === 'not applicable' || status.toLowerCase() === 'n/a' || status.toLowerCase() === 'na';
  }

  showToaster(severity: string = 'error', message: string = '', position: string = 'top-left', life: number = 3000) {
    this.toasterService.showToast({
      title: '',
      message: message,
      severity: severity,
      life: life,
      sticky: false,
      position: position,
      fullSize: true,
    });
  }



}
