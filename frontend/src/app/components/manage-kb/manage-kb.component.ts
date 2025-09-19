import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService, ProblemSolution } from '../../services/api.service';

@Component({
  selector: 'app-manage-kb',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './manage-kb.component.html',
  styleUrls: ['./manage-kb.component.css']
})
export class ManageKbComponent implements OnInit {

  allProblems: ProblemSolution[] = [];
  filteredProblems: ProblemSolution[] = [];
  _searchTerm: string = '';

  showForm = false;
  currentProblem: ProblemSolution = { Probleme: '', Solution: '' };

  constructor(private apiService: ApiService) { }

  ngOnInit(): void {
    this.loadProblems();
  }

  get searchTerm(): string {
    return this._searchTerm;
  }

  set searchTerm(value: string) {
    this._searchTerm = value;
    this.filteredProblems = this.allProblems.filter(p => 
      p.Probleme.toLowerCase().includes(value.toLowerCase()) ||
      p.Solution.toLowerCase().includes(value.toLowerCase())
    );
  }

  loadProblems(): void {
    this.apiService.getProblems().subscribe(data => {
      this.allProblems = data.sort((a,b) => (a.id ?? 0) - (b.id ?? 0));
      this.searchTerm = this._searchTerm; // Re-apply filter
    });
  }

  openForm(): void {
    this.currentProblem = { Probleme: '', Solution: '' };
    this.showForm = true;
  }

  closeForm(): void {
    this.showForm = false;
  }

  editProblem(problem: ProblemSolution): void {
    this.currentProblem = { ...problem }; 
    this.showForm = true;
  }

  saveProblem(): void {
    if (!this.currentProblem.Probleme || !this.currentProblem.Solution) {
        alert("Les champs 'Probleme' et 'Solution' sont obligatoires.");
        return;
    }

    if (this.currentProblem.id) {
      this.apiService.updateProblem(this.currentProblem.id, this.currentProblem).subscribe(() => {
        this.loadProblems();
        this.closeForm();
        window.location.reload();
      });
    } else {
      this.apiService.addProblem(this.currentProblem).subscribe(() => {
        this.loadProblems();
        this.closeForm();
        window.location.reload();
      });
    }
  }

  deleteProblem(id: number): void {
    if (confirm('Êtes-vous sûr de vouloir supprimer cet élément ?')) {
      this.apiService.deleteProblem(id).subscribe(() => {
        this.loadProblems();
        window.location.reload();
      });
    }
  }
}
